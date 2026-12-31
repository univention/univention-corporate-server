#!/usr/bin/python3
# SPDX-FileCopyrightText: 2026-2027 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only
"""Cerbos policy structures and YAML serialization."""

import io
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar

import yaml


try:
    from ruamel.yaml import YAML
    from ruamel.yaml.comments import CommentedMap, CommentedSeq
except ImportError:  # pragma: no cover - optional in developer environments
    YAML = None
    CommentedMap = dict
    CommentedSeq = list


POLICY_SCHEMA = 'https://api.cerbos.dev/latest/cerbos/policy/v1/Policy.schema.json'


class CerbosPolicy:
    """Base for Cerbos policy dataclasses."""

    schema: ClassVar[str] = POLICY_SCHEMA
    comments: dict[tuple[str | int, ...], str]

    def to_dict(self) -> dict[str, Any]:
        raise NotImplementedError

    def to_yaml(self, *, comments: bool = True) -> str:
        if comments and YAML is None:
            raise RuntimeError('The ruamel YAML engine was selected but ruamel.yaml is unavailable')

        data = self.to_dict()
        if comments:
            data = self._commented(data, ())
            writer = YAML()
            writer.default_flow_style = False
            writer.indent(mapping=2, sequence=2, offset=0)
            stream = io.StringIO()
            writer.dump(data, stream)
            body = stream.getvalue()
        else:
            body = yaml.dump(data, Dumper=_NoAliasDumper, sort_keys=False, allow_unicode=True)
        return f'# yaml-language-server: $schema={self.schema}\n\n{body}'

    def write(self, filename: str | Path, *, comments: bool = True) -> Path:
        path = Path(filename)
        path.write_text(self.to_yaml(comments=comments))
        return path

    def _commented(self, value, path):
        if isinstance(value, dict):
            if isinstance(value, CommentedMap):
                result = value
                for key in list(result):
                    result[key] = self._commented(result[key], (*path, key))
                return result
            result = CommentedMap()
            for key, item in value.items():
                result[key] = self._commented(item, (*path, key))
                comment = self.comments.get((*path, key))
                if comment:
                    result.yaml_set_comment_before_after_key(key, before=comment)
            return result
        if isinstance(value, list):
            if isinstance(value, CommentedSeq):
                result = value
                for index in range(len(result)):
                    result[index] = self._commented(result[index], (*path, index))
                return result
            result = CommentedSeq()
            for index, item in enumerate(value):
                result.append(self._commented(item, (*path, index)))
                comment = self.comments.get((*path, index))
                if comment:
                    result.yaml_set_comment_before_after_key(index, before=comment)
            return result
        return value


@dataclass
class RolePolicy(CerbosPolicy):
    schema: ClassVar[str] = POLICY_SCHEMA

    role: str
    rules: list[dict[str, Any]]
    description: str
    parent_roles: list[str]
    variables: dict[str, Any] | None = None
    disabled: bool | None = None
    source_file: str | None = None
    annotations: dict[str, Any] = field(default_factory=dict)
    comments: dict[tuple[str | int, ...], str] = field(default_factory=dict)

    def to_dict(self):
        role_policy = {
            'role': self.role,
            'version': 'default',
            # 'scope': '',
        }
        if self.variables is not None:
            role_policy['variables'] = self.variables
        role_policy['parentRoles'] = self.parent_roles
        role_policy['rules'] = self.rules
        document = {
            'apiVersion': 'api.cerbos.dev/v1',
            'description': self.description,
        }
        if self.disabled is not None:
            document['disabled'] = self.disabled
        document['rolePolicy'] = role_policy
        if self.source_file is not None:
            document['metadata'] = {'sourceFile': self.source_file, 'annotations': self.annotations}
        return document


@dataclass
class ResourcePolicy(CerbosPolicy):
    schema: ClassVar[str] = POLICY_SCHEMA

    resource: str
    rules: list[dict[str, Any]]
    description: str
    import_derived_roles: list[str] = field(default_factory=list)
    source_file: str = 'univention-udm-authorization-policies'
    configs: str = ''
    comments: dict[tuple[str | int, ...], str] = field(default_factory=dict)

    def to_dict(self):
        return {
            'apiVersion': 'api.cerbos.dev/v1',
            'description': self.description,
            'disabled': False,
            'resourcePolicy': {
                'resource': self.resource,
                'version': 'default',
                # 'scope': '',
                # 'scopePermissions': '',
                'importDerivedRoles': self.import_derived_roles,
                # 'constants':
                # 'variables':
                'rules': self.rules,
                # 'schemas': {
                #     'principalSchema': {'ref' 'cerbos:///principal.json'},
                #     'resourceSchema':: {'ref': 'cerbos:///album/object.json'},
                # }
            },
            'metadata': {
                'sourceFile': self.source_file,
                'annotations': {'configs': self.configs},
            },
        }


@dataclass
class DerivedRoles(CerbosPolicy):
    schema: ClassVar[str] = POLICY_SCHEMA

    name: str
    definitions: list[dict[str, Any]]
    description: str
    source_file: str
    comments: dict[tuple[str | int, ...], str] = field(default_factory=dict)

    def to_dict(self):
        return {
            'apiVersion': 'api.cerbos.dev/v1',
            'description': self.description,
            'derivedRoles': {'name': self.name, 'definitions': self.definitions},
            'metadata': {'sourceFile': self.source_file, 'annotations': {}},
        }


@dataclass
class Variables(CerbosPolicy):
    schema: ClassVar[str] = 'https://api.cerbos.dev/latest/cerbos/policy/v1/Policy.schema.json'

    definitions: dict[str, str]
    comments: dict[tuple[str | int, ...], str] = field(default_factory=dict)

    def to_dict(self):
        return {
            'apiVersion': 'api.cerbos.dev/v1',
            # PlanResources resolves the role check and returns an OR of the matching contexts only
            # if role and resource are checked in one exists per role; udm_assignments must not use
            # R, or the plan contains the whole context_roles list with filter and lambda operators.
            'exportVariables': {
                'name': 'udm_variables',
                'definitions': self.definitions,
            },
        }


class _NoAliasDumper(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True
