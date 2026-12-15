# SPDX-FileCopyrightText: 2025-2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

import locale
import time
from copy import deepcopy
from pathlib import Path
from subprocess import check_call, check_output
from tempfile import NamedTemporaryFile
from types import SimpleNamespace

import pytest

from univention.admin.rest.client import UDM as UDM_REST, UnprocessableEntity
from univention.config_registry import ucr
from univention.testing.strings import random_username
from univention.testing.umc import Client
from univention.testing.utils import UCSTestDomainAdminCredentials


TRANSLATIONS = {
    'de_DE': {
        'Permission denied.': 'Zugriff verweigert.',
        'No such object:': 'Das Objekt existiert nicht:',
    },
}

USE_CERBOS = ucr.is_true('directory/manager/delegative-administration/guardian')

if USE_CERBOS:
    CONFIGURE_AUTH = '/usr/share/univention-directory-manager-tools/univention-udm-authorization-policies'
else:
    CONFIGURE_AUTH = '/usr/share/univention-directory-manager-tools/univention-configure-udm-authorization'


cerbos_only = pytest.mark.skipif(not USE_CERBOS, reason='requires the Cerbos authorization engine, not the local guardian')
CERBOS_CONFIG_DIR = Path('/usr/share/univention-directory-manager-modules/policies/')

AUTH_SERVICES = [
    'univention-management-console-server.service',
    'univention-directory-manager-rest.service',
]


def translate(string: str) -> str:
    code, _ = locale.getlocale()
    return TRANSLATIONS.get(code, {}).get(string, string)


class RestClientHelper(UDM_REST):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user_module = self.get('users/user')
        self.mail_domain_module = self.get('mail/domain')
        self.group_module = self.get('groups/group')

    def get_object(self, object_type: str, dn: str, properties: list[str] | None = None):
        module = self.get(object_type)
        return module.get(dn, properties=properties)

    def remove_object(self, object_type: str, dn: str):
        module = self.get(object_type)
        obj = module.get(dn)
        obj.delete()

    def search_objects(self, object_type: str, filter_s: str = '', position: str | None = None):
        module = self.get(object_type)
        return list(module.search(filter_s, position=position))

    def modify_object(self, object_type: str, dn: str, properties: dict):
        module = self.get(object_type)
        obj = module.get(dn)
        for prop, value in properties.items():
            obj.properties[prop] = value
        obj.save()
        return obj

    def create_object(self, object_type: str, container: str, properties: dict):
        module = self.get(object_type)
        obj = module.new(position=container)
        for prop, value in properties.items():
            obj.properties[prop] = value
        obj.save()
        return obj

    def create_user(self, position: str):
        obj = self.user_module.new(position=position)
        obj.properties['username'] = random_username()
        obj.properties['password'] = 'univention'
        obj.properties['lastname'] = random_username()
        obj.save()
        return obj

    def delete_user(self, dn: str):
        obj = self.user_module.get(dn)
        obj.delete()
        with pytest.raises(UnprocessableEntity):
            self.user_module.get(dn)

    def get_user(self, dn: str, properties: list[str] | None = None):
        return self.user_module.get(dn, properties=properties)

    def search_user(self, filter_s: str, position: str | None = None):
        return list(self.user_module.search(filter_s, position=position))

    def move_user(self, dn: str, position: str):
        obj = self.user_module.get(dn)
        obj.move(position)
        return obj

    def modify_user(self, dn: str, changes: dict):
        obj = self.user_module.get(dn)
        for prop, value in changes.items():
            obj.properties[prop] = value
        obj.save()
        return obj

    def create_mail_domain(self):
        obj = self.mail_domain_module.new()
        obj.properties['name'] = random_username()
        obj.save()
        return obj

    def delete_mail_domain(self, dn: str):
        obj = self.mail_domain_module.get(dn)
        obj.delete()
        with pytest.raises(UnprocessableEntity):
            self.mail_domain_module.get(dn)

    def modify_group(self, dn: str, changes: dict):
        obj = self.group_module.get(dn)
        for prop, value in changes.items():
            obj.properties[prop] = value
        obj.save()
        return obj


class ClientHelper(Client):

    def wait_for_progress(self, object_type: str, progress_id: str):
        while True:
            req = self.umc_command('udm/progress', {'progress_id': progress_id}, object_type)
            res = req.result
            if res['finished']:
                return req
            time.sleep(1)

    def remove_object(self, object_type: str, dn: str, cleanup: bool = True, recursive: bool = True):
        options = [{
            'object': dn,
            'options': {
                'cleanup': cleanup,
                'recursive': recursive,
            },
        }]
        return self.umc_command('udm/remove', options, object_type).result[0]

    def search_objects(self, object_type: str, filter_value: str = '', container: str = 'all', flavor: str | None = None):
        search_options = {
            "container": container,
            "hidden": False,
            "objectType": object_type,
            "objectProperty": "None",
            "objectPropertyValue": filter_value,
            "fields": ["name", "path", "displayName"],
        }
        if flavor:
            search_options['flavor'] = flavor
        return self.umc_command('udm/query', search_options, object_type).result

    def create_object(self, object_type: str, container: str, properties: dict):
        options = [{
            'object': properties,
            'options': {
                'container': container,
                'objectType': object_type,
            },
        }]
        return self.umc_command('udm/add', options, object_type).result[0]

    def delete_object(self, object_type: str, dn: str) -> None:
        options = [{
            'object': dn,
            'options': {
                'cleanup': True,
                'recursive': True,
            },
        }]
        return self.umc_command('udm/remove', options, object_type).result[0]

    def move_object(self, object_type: str, dn: str, position: str):
        options = [{
            'object': dn,
            'options': {
                'container': position,
            },
        }]
        result = self.umc_command('udm/move', options, object_type).result
        return self.wait_for_progress(object_type, result['id']).result['intermediate'][0]

    def modify_object(self, object_type: str, dn: str, changes: dict):
        changes['$dn$'] = dn
        return self.umc_command('udm/put', [{'object': changes}], object_type).result[0]

    def get_object(self, object_type: str, dn: str):
        options = [dn]
        res = self.umc_command('udm/get', options, object_type)
        return res.result[0]

    def create_user(self, position: str):
        options = [{
            'object': {
                'lastname': random_username(),
                'username': random_username(),
                'password': 'univention',
            },
            'options': {
                'container': position,
                'objectType': 'users/user',
            },
        }]
        return self.umc_command('udm/add', options, 'users/user').result[0]

    def create_group(self, position: str):
        options = [{
            'object': {
                'name': random_username(),
                'description': random_username(),
            },
            'options': {
                'container': position,
                'objectType': 'groups/group',
            },
        }]
        return self.umc_command('udm/add', options, 'groups/group').result[0]

    def create_mail_domain(self, name: str, position: str):
        options = [{
            'object': {
                'name': name,
                '$policies$': {},
            },
            'options': {
                'container': position,
                'objectType': 'mail/domain',
                'objectTemplate': None,
            },
        }]
        return self.umc_command('udm/add', options, 'mail/domain').result[0]

    def get_syntax_choices(self, syntax: str, module: str, base: str | None = None, options={}):
        options = deepcopy(options)
        options['syntax'] = syntax
        if base:
            options['base'] = base
        result = self.umc_command('udm/syntax/choices', options, module)
        return result.result


@pytest.fixture
def admin_umc_client():
    client = ClientHelper.get_test_connection()
    return client


@pytest.fixture
def ouadmin_umc_client(ou):
    client = ClientHelper()
    client.authenticate(ou.admin_username, 'univention')
    return client


@pytest.fixture
def ou_helpdesk_operator_umc_client(ou):
    client = ClientHelper()
    client.authenticate(ou.helpdesk_operator_username, 'univention')
    return client


@pytest.fixture
def ou2_admin_umc_client():
    client = ClientHelper()
    client.authenticate('ou2-admin', 'univention')
    return client


@pytest.fixture
def admin_rest_client(ucr):
    return RestClientHelper(
        'https://%(hostname)s.%(domainname)s/univention/udm/' % ucr,
        username=UCSTestDomainAdminCredentials().username,
        password=UCSTestDomainAdminCredentials().bindpw,
    )


@pytest.fixture
def ouadmin_rest_client(ucr, ou):
    return RestClientHelper(
        'https://%(hostname)s.%(domainname)s/univention/udm/' % ucr,
        username=ou.admin_username,
        password='univention',
    )


@pytest.fixture
def ou_helpdesk_operator_rest_client(ucr, ou):
    return RestClientHelper(
        'https://%(hostname)s.%(domainname)s/univention/udm/' % ucr,
        username=ou.helpdesk_operator_username,
        password='univention',
    )


@pytest.fixture
def linux_client_manager_umc_client(ou):
    client = ClientHelper()
    client.authenticate(ou.client_manager_username, 'univention')
    return client


@pytest.fixture
def linux_client_manager_rest_client(ucr, ou):
    return RestClientHelper(
        'https://%(hostname)s.%(domainname)s/univention/udm/' % ucr,
        username=ou.client_manager_username,
        password='univention',
    )


@pytest.fixture(scope='session')
def ou(ldap_base):
    return SimpleNamespace(
        dn=f'ou=ou1,{ldap_base}',
        dn2=f'ou=ou2,{ldap_base}',
        admin_username='ou1-admin',
        admin_dn=f'uid=ou1-admin,cn=users,{ldap_base}',
        admin_password='univention',
        admin_dn2=f'uid=ou2-admin,cn=users,{ldap_base}',
        user_username='user1-ou1',
        user_dn=f'uid=user1-ou1,cn=users,ou=ou1,{ldap_base}',
        user2_username='user1-ou2',
        user2_dn=f'uid=user1-ou2,cn=users,ou=ou2,{ldap_base}',
        helpdesk_operator_username='ou1-helpdesk-operator',
        helpdesk_operator_dn=f'uid=ou1-helpdesk-operator,cn=users,{ldap_base}',
        client_manager_username='ou1-clientmanager',
        client_manager_dn=f'uid=ou1-clientmanager,cn=users,{ldap_base}',
        user_default_container=f'cn=users,ou=ou1,{ldap_base}',
        group_default_container=f'cn=groups,ou=ou1,{ldap_base}',
        computer_default_container=f'cn=computers,ou=ou1,{ldap_base}',
        group_dn=f'cn=group1-ou1,cn=groups,ou=ou1,{ldap_base}',
        group_name='group1-ou1',
        group2_dn=f'cn=group1-ou2,cn=groups,ou=ou2,{ldap_base}',
        group_name2='group1-ou2',
    )


@pytest.fixture
def authorization_enabled():
    """Enable authorization in the UDM library for the test function."""
    import univention.admin.authorization as udm_auth
    from univention.admin import modules
    from univention.admin.uldap import getAdminConnection

    lo_admin = getAdminConnection()[0]
    udm_auth.Authorization.enable(lambda: lo_admin)
    modules.update()


@pytest.fixture
def ou_admin_connection(authorization_enabled, ldap_base):
    """Factory for UDM library connections of an OU admin, with authorization."""
    import univention.admin.authorization as udm_auth
    from univention.admin.uldap import access

    def _create_connection(admin_dn: str, admin_password: str):
        lo = access(
            host=ucr['ldap/master'],
            port=ucr.get_int('ldap/master/port', 7389),
            base=ldap_base,
            binddn=admin_dn,
            bindpw=admin_password,
            start_tls=2,
        )
        if not lo:
            pytest.fail(f'Failed to create connection for {admin_dn}')

        authorized_connection = udm_auth.Authorization.inject_ldap_connection(lo)
        return authorized_connection

    connections = []

    def _factory(admin_dn: str, admin_password: str):
        conn = _create_connection(admin_dn, admin_password)
        connections.append(conn)
        return conn

    yield _factory

    for conn in connections:
        try:
            conn.unbind()
        except Exception:
            pass


@pytest.fixture
def sub_container_with_user(ou, udm):
    container_dn = udm.create_object(
        'container/cn',
        name=random_username(),
        userPath=1,
        position=f"cn=users,{ou.dn}",
    )
    udm.create_object(
        'users/user',
        username=random_username(),
        lastname=random_username(),
        password='univention',
        position=container_dn,
    )
    yield
    udm.cleanup()


@pytest.fixture
def setup_role(ou, udm):
    policy_files = []

    def _func(acl, role):
        path = _create_role(acl, ucr)
        if path:
            policy_files.append(path)

        _, username = udm.create_user(
            guardianRoles=[role],
            groups=[ucr.get('directory/manager/rest/authorized-groups/test-api-access')],
            policy_reference=[f'cn=organizational-unit-admins,cn=UMC,cn=policies,{ucr["ldap/base"]}'],
        )

        _restart_auth_services(USE_CERBOS)

        rest = RestClientHelper(
            'https://%(hostname)s.%(domainname)s/univention/udm/' % ucr,
            username=username,
            password='univention',
        )
        umc = ClientHelper()
        umc.authenticate(username, 'univention')
        return rest, umc

    yield _func

    _cleanup_roles(ucr, policy_files)


@pytest.fixture(scope='session')
def guardian_role():
    policy_files = []

    def _func(acl):
        path = _create_role(acl, ucr)
        if path:
            policy_files.append(path)

        _restart_auth_services(USE_CERBOS)

    yield _func

    _cleanup_roles(ucr, policy_files)


def _restart_auth_services(cerbos=False):
    services = AUTH_SERVICES.copy()
    if cerbos:
        services.append('univention-guardian-server.service')
    check_call(['systemctl', 'restart', *services])


def _create_role(acl, ucr):
    if USE_CERBOS:
        CERBOS_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(
            mode='w',
            prefix='test-',
            suffix='.policy',
            dir=CERBOS_CONFIG_DIR,
            delete=False,
        ) as tmp:
            tmp.write(acl)
            path = Path(tmp.name)

        try:
            check_call([CONFIGURE_AUTH, 'generate'])
        except Exception:
            path.unlink(missing_ok=True)
            raise

        return path

    with NamedTemporaryFile('w') as tmp:
        tmp.write(acl)
        tmp.flush()
        check_call([
            CONFIGURE_AUTH, '--store-local',
            'create-roles', '--config', tmp.name,
        ])

    return None


def _cleanup_roles(ucr, policy_files):
    if USE_CERBOS:
        for path in policy_files:
            path.unlink(missing_ok=True)
        check_call([CONFIGURE_AUTH, 'generate'])
    else:
        check_output([CONFIGURE_AUTH, '--store-local', 'prune'])
        check_output([CONFIGURE_AUTH, '--store-local', 'create-permissions'])
        check_output([CONFIGURE_AUTH, '--store-local', 'create-default-roles'])

    _restart_auth_services(USE_CERBOS)


@pytest.fixture(scope='session')
def build_acl(ldap_base, ou):
    def build_acl(role_name, user_properties, group_properties, actions="*"):
        if user_properties:
            user_properties_lines = ''.join(f'    grant properties="{p}" permission="read"\n    grant properties="{p}" permission="write"\n' for p in user_properties)
        else:
            user_properties_lines = ''
        if group_properties:
            group_properties_lines = ''.join(f'    grant properties="{p}" permission="read"\n    grant properties="{p}" permission="write"\n' for p in group_properties)
        else:
            group_properties_lines = ''

        acl = f'''
# Basic permissions for the target object type
access by role="{role_name}"
  to objecttype="users/user" position.subtree="{ou.user_default_container}"
    grant actions="{actions}"
{user_properties_lines}

access by role="{role_name}"
  to objecttype="groups/group" position.subtree="{ou.group_default_container}"
    grant actions="{actions}"
{group_properties_lines}

# Container permissions - needed to navigate and create objects
access by role="{role_name}"
  to objecttype="container/cn" position.subtree="{ou.dn}"
    grant actions="search,read"
    grant properties="*" permission="read"

access by role="{role_name}"
  to objecttype="container/ou" position.subtree="{ou.dn}"
    grant actions="search,read"
    grant properties="*" permission="read"

# Policy permissions - needed for user/group management
access by role="{role_name}"
  to objecttype="policies/desktop"
    grant actions="search,read"
    grant properties="*" permission="read"

access by role="{role_name}"
  to objecttype="policies/pwhistory"
    grant actions="search,read"
    grant properties="*" permission="read"

access by role="{role_name}"
  to objecttype="policies/umc"
    grant actions="search,read"
    grant properties="*" permission="read"

# LDAP Base permissions - needed for basic LDAP operations
access by role="{role_name}"
  to objecttype="container/dc" position.base="{ldap_base}"
    grant actions="search,read"
    grant properties="*" permission="read"'''
        return acl
    return build_acl
