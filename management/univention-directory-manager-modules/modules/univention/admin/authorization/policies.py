#!/usr/bin/python3
# SPDX-FileCopyrightText: 2025-2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only
"""
Generate Cerbos policies for UDM authorization.

The script registers Cerbos policies in LDAP by default.
With --local, it writes policy files below /usr/share/univention-guardian-server/policies/udm/:

* resource_policies/**.yaml contain one resource policy per UDM module,
  with supported UDM object actions, a property wildcard and global deny rules.
* role_policies/**.yaml contain DSL-generated role policies and the domain
  administrator role policy.
* variables/**.yaml contain reusable positional context predicates.
"""

import argparse
import gzip
import json
import logging
import shutil
import subprocess
import sys
import tarfile
import xml.etree.ElementTree as ET  # noqa: S405
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

import univention.admin.modules
import univention.admin.uldap
import univention.logging
from univention.admin.authorization.cerbos_policy import ResourcePolicy, RolePolicy, Variables
from univention.admin.authorization.config import ROLE_POLICY_PARENT, DSLSyntaxError, UDMAuthorizationConfig
from univention.admin.authorization.rule_merge import merge_role_rules
from univention.admin.authorization.utils import udm_object_action, udm_property_action_wildcards, udm_resource_kind
from univention.config_registry import ucr


log = logging.getLogger('ACL').getChild(__name__)

COMPOSE_FILE = '/usr/share/univention-guardian-server/docker-compose.yaml'
COMPOSE_PROJECT = 'univention-guardian-server'
POLICY_ROOT = Path('/usr/share/univention-guardian-server/policies/udm')
POLICY_TMP = Path('/var/lib/univention-directory-manager-modules/policies/')
TEST_ROOT = Path('/usr/share/univention-directory-manager-modules/policies/tests')
TEST_FIXTURE_BASE = 'dc=ucs,dc=test'
REPORT_MODULES = {'users/user', 'groups/group'}
DOMAIN_ADMIN_ROLE = 'udm:default-roles:domain-administrator'
REGISTRATION_PACKAGE = 'univention-directory-manager-tools'
REGISTRATION_NAME = 'udm-policies'
REGISTRATION_META = {'app': 'udm', 'version': '1'}
# '*' would also allow the restricting none/writeonly/readonly permissions, which hide every property
DOMAIN_ADMIN_ACTIONS = (
    'udm:object:*',
    udm_property_action_wildcards('*', 'read'),
    udm_property_action_wildcards('*', 'search'),
    udm_property_action_wildcards('*', 'write'),
)


class _NoAliasDumper(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True


def sanitize_filename(name):
    return ''.join(ch if ch.isalnum() or ch in '._-' else '-' for ch in name.replace('/', '-')).strip('-') or 'policy'


class UniventionDirectoryManagerPolicies:
    """Generate and validate the complete Cerbos policy tree for UDM."""

    @classmethod
    def main(cls, args=None):
        univention.admin.modules.update()
        cls(args).execute()

    def __init__(self, args):
        self.args = self.parse_args(args)
        self._module_property_cache = {}
        self._ldap = None

    def execute(self):
        return self.args.func()

    @staticmethod
    def _require_primary():
        if ucr.get('server/role') != 'domaincontroller_master':
            raise SystemExit('error: policy registration is only supported on the Primary Directory Node')

    @staticmethod
    def _compile_bundle(tree):
        # Directories and test fixtures alone are not a policy bundle.
        for path in tree.rglob('*'):
            if path.is_file() and path.suffix in ('.yaml', '.yml', '.json'):
                with path.open() as stream:
                    policy = yaml.safe_load(stream)
                if isinstance(policy, dict) and any(policy.get(key) for key in ('resourcePolicy', 'rolePolicy', 'principalPolicy', 'derivedRoles', 'exportVariables')):
                    break
        else:
            raise SystemExit('error: refusing to publish an empty policy tree')

        command = [
            '/usr/bin/docker-compose', '-f', COMPOSE_FILE, '-p', COMPOSE_PROJECT,
            'run', '--rm', '--no-deps', '-e', 'CERBOS_NO_TELEMETRY=1',
            '-v', f'{tree.resolve()}:/policies:ro',
            'cerbos', 'compile', '--skip-tests', '--no-color', '/policies',
        ]
        try:
            subprocess.run(command, check=True, timeout=300)
        except (OSError, subprocess.SubprocessError) as exc:
            raise SystemExit(f'error: Cerbos policy compilation failed: {exc}') from exc

    def generate(self):
        if not self.args.local:
            self._require_primary()
        output_dir = Path(self.args.output_dir)
        POLICY_TMP.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=POLICY_TMP, prefix='.udm-policies-') as tmp:
            self.output_root = Path(tmp) / 'policies'
            self.output_root.mkdir(mode=0o755)
            self.generate_all()
            self._compile_bundle(self.output_root)
            if self.args.archive or not self.args.local:
                archive = Path(self.args.archive) if self.args.archive else Path(tmp) / 'udm-policies.tar.gz'
                self._create_archive(self.output_root, archive)
                if not self.args.local:
                    self._register_bundle(archive)
            if self.args.local:
                log.info('Replace policy tree: %s -> %s', self.output_root, output_dir)
                if output_dir.exists():
                    shutil.rmtree(output_dir)
                output_dir.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(self.output_root, output_dir)

    def register(self):
        self._require_primary()
        archive = Path(self.args.bundle)
        if not archive.is_file():
            raise SystemExit(f'error: policy bundle not found: {archive}')

        POLICY_TMP.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=POLICY_TMP, prefix='.udm-policy-registration-') as tmp:
            tree = Path(tmp) / 'policies'
            tree.mkdir(mode=0o755)
            # validate and register the same snapshot, not a mutable input file
            snapshot = Path(tmp) / 'bundle.tar.gz'
            shutil.copyfile(archive, snapshot)
            try:
                with tarfile.open(snapshot, 'r:*') as tar:
                    for member in tar.getmembers():
                        target = (tree / member.name).resolve()
                        if not target.is_relative_to(tree) or not (member.isfile() or member.isdir()):
                            raise SystemExit(f'error: unsafe archive member: {member.name}')

                        tar.extract(member, tree, set_attrs=False)  # nosec B202
            except (OSError, tarfile.TarError) as exc:
                raise SystemExit(f'error: cannot extract policy bundle: {exc}') from exc

            self._compile_bundle(tree)
            self._register_bundle(snapshot)

    @staticmethod
    def _create_archive(source, archive):
        archive.parent.mkdir(parents=True, exist_ok=True)
        # Stable tar headers and gzip timestamp prevent needless LDAP updates
        # and Cerbos restarts when identical policies are generated again.
        with archive.open('wb') as output, gzip.GzipFile(fileobj=output, mode='wb', filename='', mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode='w') as tar:
                for path in sorted(source.rglob('*')):
                    info = tar.gettarinfo(str(path), arcname=str(path.relative_to(source)))
                    info.mtime = 0
                    info.uid = info.gid = 0
                    info.uname = info.gname = ''
                    if info.isfile():
                        with path.open('rb') as stream:
                            tar.addfile(info, stream)
                    else:
                        tar.addfile(info)

    @staticmethod
    def _installed_package_version():
        command = ['dpkg-query', '-W', '-f=${Version}', REGISTRATION_PACKAGE]
        try:
            version = subprocess.run(command, capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError) as exc:
            raise SystemExit(f'error: cannot determine installed {REGISTRATION_PACKAGE} version: {exc}') from exc
        if not version:
            raise SystemExit(f'error: {REGISTRATION_PACKAGE} has no installed version')
        return version

    def _register_bundle(self, archive):
        """Publish a tar archive to LDAP via the standard UCS data extension mechanism."""
        if not archive.is_file():
            raise SystemExit(f'error: policy bundle not found: {archive}')

        version = self._installed_package_version()
        command = [
            sys.executable, '-m', 'univention.lib.ldap_extension', 'ucs_registerLDAPExtension',
            '--packagename', REGISTRATION_PACKAGE,
            '--packageversion', version,
            '--name', REGISTRATION_NAME,
            '--data', str(archive.resolve()),
            '--data_meta', json.dumps(REGISTRATION_META, separators=(',', ':')),
            '--data_type', 'guardian/policy-bundle',
        ]
        log.info('Registering %s in LDAP as %s (package version %s)', archive, REGISTRATION_NAME, version)
        try:
            subprocess.run(command, check=True)
        except OSError as exc:
            raise SystemExit(f'error: cannot execute LDAP registration: {exc}') from exc
        except subprocess.CalledProcessError as exc:
            raise SystemExit(f'error: LDAP registration failed (exit code {exc.returncode})') from exc

    def parse_args(self, args=None):
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--binddn', help='unused with machine connections', default=ucr['ldap/hostdn'])
        parser.add_argument('--bindpwdfile', help='password file')
        parser.add_argument(
            '--ldap-connection',
            choices=('machine', 'admin'),
            default='machine',
            help='LDAP account used for module introspection (default: machine)',
        )

        parser.add_argument('--output-dir', default=str(POLICY_ROOT), help='Root directory for Cerbos UDM policies')
        subparsers = parser.add_subparsers(dest='action', title='actions', required=True)

        subparser = subparsers.add_parser('generate')
        subparser.set_defaults(func=self.generate)
        subparser.add_argument('-v', '--verbose', action='store_true', help='Log every generated policy file')
        subparser.add_argument('--config-dir', default='/usr/share/univention-directory-manager-modules/policies/')
        subparser.add_argument('--archive', help='Also write the generated policy tree as a gzip-compressed tar archive')
        mode = subparser.add_mutually_exclusive_group()
        mode.add_argument('--register', dest='local', action='store_false', help='Register in LDAP (default)')
        mode.add_argument('--local', action='store_true', help='Replace local UDM policies instead of registering in LDAP')
        subparser.set_defaults(local=False)
        subparser.add_argument('--strict', dest='strict', action='store_true', default=True)
        subparser.add_argument('--unstrict', dest='strict', action='store_false')
        subparser.add_argument('--no-comments', dest='comments', action='store_false', help='Omit comments from generated YAML')
        subparser.set_defaults(comments=True)
        subparser.add_argument('--exclude-tests', action='store_true', help='Do not include installed-policy test suites in the generated bundle')
        subparser.add_argument('--test-dir', type=Path, default=TEST_ROOT, help='Directory containing packaged Cerbos test suites')

        subparser = subparsers.add_parser('register', help='Register an existing policy bundle archive in LDAP')
        subparser.set_defaults(func=self.register)
        subparser.add_argument('bundle', help='Path to a generated tar or tar.gz policy bundle')

        subparser = subparsers.add_parser('test', help='Generate temporary bundles and execute Cerbos policy tests')
        subparser.set_defaults(func=self.run_tests)
        subparser.add_argument('--config-dir', default='/usr/share/univention-directory-manager-modules/policies/')
        subparser.add_argument('--test-dir', type=Path, default=TEST_ROOT)
        subparser.add_argument('--strict', dest='strict', action='store_true', default=True)
        subparser.add_argument('--unstrict', dest='strict', action='store_false', help='Disable Cerbos strict evaluation and DSL strict checking')
        subparser.add_argument('--no-comments', dest='comments', action='store_false', help='Omit comments from generated YAML')
        subparser.set_defaults(comments=True)
        subparser.add_argument('--runner', choices=('docker', 'local'), default='docker', help='Run Cerbos via Docker (default) or a local binary')
        subparser.add_argument('--image', help='Docker image containing the Cerbos ldapDN extension')
        subparser.add_argument('--cerbos-binary', default='cerbos', help='Local Cerbos binary for --runner=local')
        subparser.add_argument('--test-filter', help='Forward a Cerbos test filter to cerbos compile')
        subparser.add_argument('--junit', metavar='FILE', help='Write the results of all runs to FILE in JUnit format')
        subparser.add_argument('-v', '--verbose', action='store_true', help='Log every generated policy file and the temporary test directories')

        subparser = subparsers.add_parser('prune')
        subparser.set_defaults(func=self.prune)
        subparser.add_argument('--resources', action='store_true')
        subparser.add_argument('--all', action='store_true')
        subparser.add_argument('--default-roles', action='store_true')
        subparser.add_argument('--name')

        return parser.parse_args(args)

    def prune(self):
        generated = Path(self.args.output_dir)
        if self.args.resources:
            generated = generated / 'resources'
        elif self.args.name:
            generated = generated / self.args.name
        elif self.args.default_roles:
            generated = generated / 'udm-default-authorization-roles'
        elif not self.args.all:
            raise SystemExit('error: no option given')

        if not generated.exists():
            return
        for path in sorted(generated.rglob('*'), reverse=True):
            if path.is_file():
                path.unlink()
            elif path.is_dir():
                path.rmdir()

    def generate_all(self):
        self.generate_principal_schema()
        self.generate_resource_schemas()
        compiled = self.generate_roles_from_acl()
        self.generate_resource_policies(compiled)
        self.generate_domain_administrator_role_policy()
        if not getattr(self.args, 'exclude_tests', False) and self.args.action == 'generate':
            suites = self._discover_test_suites(self.args.test_dir)
            self._copy_test_suites([suite for suite in suites if not list(suite.glob('*.policy'))])

    @staticmethod
    def _discover_test_suites(test_dir):
        root = Path(test_dir)
        if not root.exists():
            log.info('No Cerbos test suites found under %s', root)
            return []
        return sorted(path for path in root.iterdir() if path.is_dir())

    def _copy_test_suites(self, suites):
        """Copy test fixtures, never test-specific DSL policies, into a bundle."""
        if not suites:
            return

        dest = self.output_root / '_tests'
        dest.mkdir(parents=True, exist_ok=True)
        ldap_base = ucr.get('ldap/base') or TEST_FIXTURE_BASE
        for suite in suites:
            target = dest / suite.name
            shutil.copytree(suite, target)
            for path in target.rglob('*.policy'):
                path.unlink()
            if ldap_base != TEST_FIXTURE_BASE:
                for path in target.rglob('*.yaml'):
                    content = path.read_text()
                    path.write_text(content.replace(TEST_FIXTURE_BASE, ldap_base))

    def _compile_tests(self, tree, run):
        """Compile a temporary tree, using the same Cerbos CLI as the old runner."""
        if self.args.runner == 'docker':
            image = self.args.image
            if image is None:
                with open(COMPOSE_FILE) as fd:
                    image = yaml.safe_load(fd)['services']['cerbos']['image']
            command = [
                'docker', 'run', '--rm', '--volume', f'{tree}:/policies:ro',
                '--entrypoint', '/cerbos', image, 'compile',
            ]
            policy_dir = '/policies'
        else:
            command = [self.args.cerbos_binary, 'compile']
            policy_dir = str(tree)

        if self.args.strict:
            command.append('--strict-evaluation')

        if self.args.test_filter:
            command.extend(['--test-filter', self.args.test_filter])

        if self.args.junit:
            command.extend(['--test-output', 'junit'])

        command.append(policy_dir)
        if self.args.verbose:
            log.info('Running Cerbos tests: %s', tree)

        kwargs = {}
        if self.args.junit:
            kwargs.update(stdout=subprocess.PIPE, text=True)

        try:
            proc = subprocess.run(command, check=False, **kwargs)
        except FileNotFoundError as exc:
            raise SystemExit(f'error: executable not found: {exc.filename}') from exc

        if self.args.junit:
            self._collect_junit(run, proc.stdout)
        return proc.returncode

    def _collect_junit(self, run, output):
        """Add the test suites of one run to the combined JUnit report."""
        try:
            suites = ET.fromstring(output).findall('testsuite')  # noqa: S314
        except ET.ParseError:
            # cerbos compile failed before running any test, e.g. on an invalid policy
            suite = ET.Element('testsuite', name=run, tests='1', errors='1')
            case = ET.SubElement(suite, 'testcase', classname=run, name='cerbos compile')
            ET.SubElement(case, 'error', message='cerbos compile produced no test results').text = output
            suites = [suite]

        for suite in suites:
            print(f"{suite.get('name')}: {suite.get('tests')} tests, {suite.get('failures', '0')} failed, {suite.get('errors', '0')} errors", flush=True)
            self.junit.append(suite)

    def run_tests(self):
        """Test installed policies and each suite with its own DSL in isolation."""
        suites = self._discover_test_suites(self.args.test_dir)
        if not suites:
            raise SystemExit(f'error: no test suites found in {self.args.test_dir}')

        installed = []
        isolated = []
        for suite in suites:
            (isolated if list(suite.glob('*.policy')) else installed).append(suite)

        POLICY_TMP.mkdir(parents=True, exist_ok=True)
        result = 0
        self.junit = ET.Element('testsuites')
        with TemporaryDirectory(dir=POLICY_TMP, prefix='.udm-cerbos-tests-') as tmp:
            workdir = Path(tmp)
            runs = ([('installed', installed, Path(self.args.config_dir))] if installed else [])
            runs.extend((f'isolated-{suite.name}', [suite], suite) for suite in isolated)

            for name, selected, config_dir in runs:
                print(f'== Cerbos tests: {name}', flush=True)
                self.output_root = workdir / name
                self.output_root.mkdir()
                original_config_dir = self.args.config_dir

                try:
                    self.args.config_dir = str(config_dir)
                    self.generate_all()
                finally:
                    self.args.config_dir = original_config_dir

                self._copy_test_suites(selected)
                code = self._compile_tests(self.output_root, name)
                if code:
                    result = code

        if self.args.junit:
            ET.ElementTree(self.junit).write(self.args.junit, encoding='utf-8', xml_declaration=True)

        if result:
            raise SystemExit(result)

    def _log_written(self, kind, path):
        if self.args.verbose:
            log.info('Wrote Cerbos %s: %s', kind, path.relative_to(self.output_root))

    def generate_principal_schema(self):
        pass  # TODO: write to _schemas/principal.json

    def generate_resource_schemas(self):
        pass  # TODO: write to _schemas/resources/<resource>.json

    def generate_roles_from_acl(self):
        """Collect all DSL grants before writing one role policy per role."""
        compiled = {'imports': {}, 'resourceRules': {}, 'configs': []}
        derived_dir = self.output_root / 'derived_roles'
        derived_dir.mkdir(parents=True, exist_ok=True)
        (self.output_root / 'role_policies').mkdir(parents=True, exist_ok=True)
        (self.output_root / 'variables').mkdir(parents=True, exist_ok=True)

        role_rules = {}
        role_sources = {}
        variables = {}
        # (role, resource, action) -> DSL files, for grants with and without value constraints
        constrained = {}
        unrestricted = {}
        for config in sorted(Path(self.args.config_dir).glob('*.policy')):
            conf = UDMAuthorizationConfig(config, strict=self.args.strict)
            conf.parse()
            data = conf.to_policy_data(commented=self.args.comments)

            for name, expr in data['variables'].items():
                if name in variables and variables[name] != expr:
                    raise ValueError(f'Conflicting CEL variable {name!r} in {config}')
                variables[name] = expr

            for role, rules in data['roles'].items():
                if role == DOMAIN_ADMIN_ROLE:
                    # the domain administrator has its own unconditional policy.
                    # do not let DSL file order override the generated policy.
                    log.info('Skipping DSL rules for the domain administrator in %s', config)
                    continue
                role_rules.setdefault(role, []).extend(rules)
                role_sources.setdefault(role, []).append(str(config))

            for key in data.get('constrainedActions', ()):
                constrained.setdefault(tuple(key), set()).add(str(config))
            for key in data.get('unrestrictedActions', ()):
                unrestricted.setdefault(tuple(key), set()).add(str(config))

            if data['derivedRoles']:
                document = conf._derived_roles_document(data['derivedRoles'])
                path = derived_dir / f'{sanitize_filename(data["derivedRoleSet"])}.yaml'
                document.write(path, comments=self.args.comments)
                self._log_written('derived roles', path)

            for resource, rules in data['resources'].items():
                compiled['resourceRules'].setdefault(resource, []).extend(rules)
                if data['derivedRoles'] and any(rule.get('derivedRoles') for rule in rules):
                    compiled['imports'].setdefault(resource, set()).add(data['derivedRoleSet'])
            compiled['configs'].append(config.stem)

        # export all variables once; generating per file previously discarded
        # variables referenced by rules originating from earlier DSL files.
        self.generate_variables(variables)

        self._check_constrained_grants(constrained, unrestricted)
        merged, unexpanded = merge_role_rules(role_rules, self._module_properties, self._action_sort_key)
        for role, resource, action in unexpanded:
            log.warning('Unknown UDM module, cannot expand %s of %s on %s', action, role, resource)

        for role in sorted(merged):
            document = RolePolicy(
                role=role,
                rules=merged[role],
                description=f'Automatically generated UDM role policy for {role}.',
                disabled=False,
                variables={'import': ['udm_variables']},
                parent_roles=[ROLE_POLICY_PARENT],
                source_file=', '.join(dict.fromkeys(role_sources[role])),
            )
            path = self.output_root / 'role_policies' / f'{sanitize_filename(role)}.yaml'
            document.write(path, comments=self.args.comments)
            self._log_written('role policy', path)

        return compiled

    @staticmethod
    def _check_constrained_grants(constrained, unrestricted):
        """
        Reject a value-constrained grant if another DSL file grants the same action without constraint.

        The generated rules OR all grants of an action, including property
        wildcards, so the unconstrained grant would bypass the constraint.
        Conflicts within one DSL file are already rejected by the DSL compiler.
        """
        for (role, resource, action), files in sorted(constrained.items()):
            permission = action.rsplit(':', 1)[-1]
            for other in (action, f'udm:property:*:{permission}'):
                bypassing = unrestricted.get((role, resource, other), set()) - files
                if bypassing:
                    raise DSLSyntaxError(
                        f'{role} on {resource}: unconstrained {other} in {", ".join(sorted(bypassing))} '
                        f'bypasses constrained {action} in {", ".join(sorted(files))}',
                    )

    def _ldap_connection(self):
        """Return an LDAP connection to load extended attributes, or None if unavailable."""
        if self._ldap is None:
            try:
                if self.args.ldap_connection == 'admin':
                    password = Path(self.args.bindpwdfile).read_text().strip() if self.args.bindpwdfile else None
                    lo = univention.admin.uldap.access(
                        host=ucr['ldap/master'],
                        port=int(ucr.get('ldap/master/port', '7389')),
                        base=ucr['ldap/base'],
                        binddn=self.args.binddn,
                        bindpw=password,
                    )
                    po = univention.admin.uldap.position(lo.base)
                else:
                    lo, po = univention.admin.uldap.getMachineConnection(ldap_master=True)
                self._ldap = (lo, po)
            except Exception as exc:
                log.warning('Cannot connect to LDAP, extended attributes are not part of the policies: %s', exc)
                self._ldap = False
        return self._ldap or None

    def _module_properties(self, resource):
        """Return the UDM properties of a resource kind, including extended attributes, or None if unknown."""
        modname = resource.split(':', 2)[2]
        if modname not in self._module_property_cache:
            module = univention.admin.modules.get(modname)
            if module is None:
                self._module_property_cache[modname] = None
            else:
                ldap = self._ldap_connection()
                if ldap:
                    lo, po = ldap
                    univention.admin.modules.update_extended_attributes(lo, module, po)
                # the same names as in the actions UDM asks for, see udm_property_action()
                self._module_property_cache[modname] = sorted({prop.replace(':', '-').replace('*', '-') for prop in module.property_descriptions})
        return self._module_property_cache[modname]

    def generate_domain_administrator_role_policy(self):
        """
        Allow all positive UDM actions for the domain administrator.

        Resource kinds are enumerated because resource policies are exact-kind
        policies. Avoid `*` as an action, as negative permission signals must
        never be allowed to the domain administrator.
        """
        # rules = [
        #     {
        #         'resource': udm_resource_kind(modname),
        #         'allowActions': list(DOMAIN_ADMIN_ACTIONS),
        #     }
        #     for modname in sorted(univention.admin.modules.modules)
        # ]
        rules = [
            {
                'resource': udm_resource_kind('*'),
                'allowActions': list(DOMAIN_ADMIN_ACTIONS),
            },
        ]
        document = RolePolicy(
            role=DOMAIN_ADMIN_ROLE,
            rules=rules,
            description='Domain administrators may perform all positive UDM actions.',
            parent_roles=[ROLE_POLICY_PARENT],
        )
        path = self.output_root / 'role_policies' / f'{sanitize_filename(DOMAIN_ADMIN_ROLE)}.yaml'
        path.parent.mkdir(parents=True, exist_ok=True)
        document.write(path, comments=self.args.comments)
        self._log_written('domain administrator role policy', path)
        return path

    def generate_variables(self, variable_definitions):
        definitions = {
            'udm_assignments': ('has(P.attr.context_roles) ? P.attr.context_roles.filter(a, has(a.position)) : []'),
        }

        definitions.update(variable_definitions)
        variables = Variables(definitions)
        variables.write(self.output_root / 'variables' / 'udm_variables.yaml', comments=self.args.comments)

    def generate_resource_policies(self, compiled):
        # derived_roles/common_roles.yaml
        # derived_roles/common_vars.yaml
        # resource_policies/<domain>/<resource>.yaml
        # resource_policies/<domain>/<resource>_test.yaml
        # resource_policies/<domain>/testdata/principals.yaml
        # resource_policies/<domain>/testdata/resources.yaml
        # role_policies/<role>.yaml
        # role_policies/<tenant>/<role>.yaml
        resource_dir = self.output_root / 'resource_policies' / 'udm'
        (resource_dir / 'testdata').mkdir(parents=True, exist_ok=True)
        for dirname in ('derived_roles', 'role_policies', 'variables'):
            (self.output_root / dirname).mkdir(parents=True, exist_ok=True)

        # if self.args.ldap_connection == 'machine':
        #     lo, po = univention.admin.uldap.getMachineConnection(ldap_master=True)
        # else:
        #     password = None
        #     if self.args.bindpwdfile:
        #         password = Path(self.args.bindpwdfile).read_text().strip()
        #     lo = univention.admin.uldap.access(
        #         host=ucr['ldap/master'],
        #         port=int(ucr.get('ldap/master/port', '7389')),
        #         base=ucr['ldap/base'],
        #         binddn=self.args.binddn,
        #         bindpw=password,
        #     )
        #     po = univention.admin.uldap.position(lo.base)
        written = []
        for modname, module in sorted(univention.admin.modules.modules.items()):
            # univention.admin.modules.init(lo, po, module)
            resource = udm_resource_kind(modname)

            imported_derived_roles = sorted(compiled['imports'].get(resource, set()))
            resource_rules = compiled['resourceRules'].get(resource, [])
            policy = self._resource_policy(modname, module, imported_derived_roles, resource_rules, compiled['configs'])

            path = resource_dir / f'{sanitize_filename(modname)}.yaml'
            document = policy.to_yaml(comments=self.args.comments)
            schema, _, body = document.partition('\n\n')
            path.write_text(
                schema + '\n\n' + self._resource_policy_comments(modname, module) + body,
            )
            written.append(path)
            self._log_written('resource policy', path)
        return written

    def _resource_policy(self, modname, module, imported_derived_roles, resource_rules, configs):
        """
        Permit supported UDM operations and all UDM property permission signals.

        The role policies grant actual permissions. The resource policy also
        limits object actions to operations offered by the UDM module.
        Properties are deliberately not enumerated (extended attributes).
        """
        object_actions = self._object_actions(modname, module)
        rules = self._global_deny_rules(modname)
        rules.append(
            {
                # parent role of all generated role policies. Never assigned to a user;
                # the role policies narrow it down to what each role may do
                'name': f'allow-role-policy-actions-{modname.replace("/", "-")}',
                'actions': [*object_actions, 'udm:property:*:*'],
                'effect': 'EFFECT_ALLOW',
                'roles': [ROLE_POLICY_PARENT],
            },
        )
        return ResourcePolicy(
            resource=udm_resource_kind(modname),
            rules=rules + resource_rules,
            description=f'Defines the possible actions of the UDM module "{modname}" resource',
            import_derived_roles=imported_derived_roles,
            configs=', '.join(configs),
        )

    def _object_actions(self, modname, module):
        """Return the object actions actually supported by a UDM module."""
        mod = univention.admin.modules.get(modname)
        actions = []
        if univention.admin.modules.supports(modname, 'add') or modname == 'settings/license':
            actions.append(udm_object_action('create'))
        if univention.admin.modules.supports(modname, 'edit') or modname == 'settings/license':
            actions.append(udm_object_action('modify'))
            if all(prop.may_change for prop in mod.property_descriptions.values() if prop.identifies):
                actions.append(udm_object_action('rename'))
        if univention.admin.modules.supports(modname, 'remove'):
            actions.append(udm_object_action('remove'))
        if univention.admin.modules.supports(modname, 'move') or univention.admin.modules.supports(modname, 'subtree_move'):
            actions.append(udm_object_action('move'))
        if univention.admin.modules.supports(modname, 'search'):
            actions.extend([udm_object_action('search'), udm_object_action('read')])
        if univention.admin.modules.supports(modname, 'restore'):
            actions.append(udm_object_action('restore'))
        if modname in REPORT_MODULES:  # FIXME: detect dynamically if module supports it
            actions.append(udm_object_action('report-create'))
        return sorted(set(actions), key=self._action_sort_key)

    def _resource_policy_comments(self, modname, module):
        """Human-readable module capabilities; not policy conditions."""
        actions = set(self._object_actions(modname, module))
        description = str(getattr(module, 'short_description', '') or '').replace('\n', ' ')
        object_actions = []
        for action in ('create', 'search', 'read', 'modify', 'rename', 'move', 'remove', 'restore', 'report-create'):
            supported = 'yes' if udm_object_action(action) in actions else 'no'
            object_actions.append(f'#   {action:<13} {supported}')
        # property_actions = [udm_property_action_wildcards(propname, '*') for propname in module.property_descriptions]
        lines = [
            '# auto-generated UDM resource policy',
            '# this file will be overwritten via univention-udm-authorization-policies!',
            f'# Module: {modname} ({description})',
            '# Supported object actions:',
            *object_actions,
            f'# Properties: {len(getattr(module, "property_descriptions", {}))} UDM property definitions + extended attributes',
            # *[f'#  {prop}' for prop in property_actions],
            '',
        ]
        return '\n'.join(lines) + '\n'

    def _global_deny_rules(self, modname):
        global_rules = [
            {
                # another role of a domain administrator must not hide properties or make them read-only or write-only
                'name': 'deny-property-restrictions-for-domain-administrator',
                'actions': [udm_property_action_wildcards('*', permission) for permission in ('none', 'readonly', 'writeonly')],
                'roles': [ROLE_POLICY_PARENT],
                'effect': 'EFFECT_DENY',
                'condition': {'match': {'expr': f'"{DOMAIN_ADMIN_ROLE}" in P.roles'}},
            },
        ]
        if modname == 'users/user':
            global_rules.append(
                {
                    # nobody may manage a user with UID 0, neither the current nor the new state
                    'name': 'deny-uid-number-zero',
                    'actions': ['udm:*:*:*', 'udm:*:*', 'udm:*'],
                    'roles': ['*'],
                    'effect': 'EFFECT_DENY',
                    'condition': {
                        'match': {
                            'any': {
                                'of': [
                                    {'expr': 'has(R.attr.properties.uidNumber) && R.attr.properties.uidNumber == 0'},
                                    {'expr': 'has(R.attr.new) && has(R.attr.new.properties.uidNumber) && R.attr.new.properties.uidNumber == 0'},
                                ],
                            },
                        },
                    },
                },
            )
        return global_rules

    @staticmethod
    def _action_sort_key(action):
        order = {
            'create': 0,
            'search': 1,
            'read': 2,
            'modify': 3,
            'rename': 4,
            'move': 5,
            'remove': 6,
            'restore': 7,
            'report-create': 8,
        }
        if action.startswith('udm:object:'):
            return (0, order.get(action.rsplit(':', 1)[-1], 99), action)
        return (1, action)


def main(args=None):
    univention.logging.basicConfig(level=logging.INFO)
    return UniventionDirectoryManagerPolicies.main(args)


if __name__ == '__main__':
    sys.exit(main())
