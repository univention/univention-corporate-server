#!/usr/bin/python3
# SPDX-FileCopyrightText: 2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

import importlib.util
import pathlib

import pytest


_PATH = pathlib.Path(__file__).parent.parent / 'modules/univention/admin/authorization/rule_merge.py'
_SPEC = importlib.util.spec_from_file_location('rule_merge', _PATH)
rule_merge = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(rule_merge)

GROUPS = 'udm:module:groups/group'
OWN_OU = {'expr': 'own OU'}
DOMAIN_USERS = {'expr': 'Domain Users'}
MODULES = {GROUPS: ['description', 'name', 'users']}


def merge(role_rules, modules=MODULES):
    merged, unexpanded = rule_merge.merge_role_rules(role_rules, modules.get)
    return merged, unexpanded


def condition_of(rules, action):
    matching = [rule for rule in rules if action in rule['allowActions']]
    assert len(matching) == 1, f'{action} must occur in exactly one rule: {matching}'
    return matching[0].get('condition', {}).get('match')


def any_of(condition):
    """Return the alternatives of an any.of condition, independent of their order."""
    assert set(condition) == {'any'}, condition
    return sorted(condition['any']['of'], key=repr)


def test_wildcard_and_explicit_property_are_ored():
    merged, _ = merge(
        {
            'r': [
                {'resource': GROUPS, 'allowActions': ['udm:property:*:write'], 'condition': {'match': OWN_OU}},
                {'resource': GROUPS, 'allowActions': ['udm:property:users:write'], 'condition': {'match': DOMAIN_USERS}},
            ],
        },
    )
    rules = merged['r']
    assert not any('udm:property:*:write' in rule['allowActions'] for rule in rules)
    assert any_of(condition_of(rules, 'udm:property:users:write')) == sorted([OWN_OU, DOMAIN_USERS], key=repr)
    assert condition_of(rules, 'udm:property:description:write') == OWN_OU


def test_identical_actions_of_several_rules_are_ored():
    merged, _ = merge(
        {
            'r': [
                {'resource': GROUPS, 'allowActions': ['udm:object:read'], 'condition': {'match': OWN_OU}},
                {'resource': GROUPS, 'allowActions': ['udm:object:read'], 'condition': {'match': DOMAIN_USERS}},
            ],
        },
    )
    assert any_of(condition_of(merged['r'], 'udm:object:read')) == sorted([OWN_OU, DOMAIN_USERS], key=repr)


def test_unconditional_grant_absorbs_conditions():
    merged, _ = merge(
        {
            'r': [
                {'resource': GROUPS, 'allowActions': ['udm:property:*:read'], 'condition': {'match': OWN_OU}},
                {'resource': GROUPS, 'allowActions': ['udm:property:name:read']},
            ],
        },
    )
    assert condition_of(merged['r'], 'udm:property:name:read') is None
    assert condition_of(merged['r'], 'udm:property:users:read') == OWN_OU


@pytest.mark.parametrize(
    'restriction, folded_into, not_folded_into',
    [
        ('readonly', 'write', 'read'),
        ('writeonly', 'read', 'write'),
        ('none', 'read', None),
        ('none', 'write', None),
    ],
)
def test_restriction_of_another_role_is_folded(restriction, folded_into, not_folded_into):
    merged, _ = merge(
        {
            'writer': [{'resource': GROUPS, 'allowActions': ['udm:property:*:read', 'udm:property:*:write'], 'condition': {'match': OWN_OU}}],
            'restricted': [{'resource': GROUPS, 'allowActions': [f'udm:property:users:{restriction}'], 'condition': {'match': DOMAIN_USERS}}],
        },
    )
    term = {'all': {'of': [{'expr': '"restricted" in P.roles'}, DOMAIN_USERS]}}
    rules = merged['writer']
    assert condition_of(rules, f'udm:property:users:{folded_into}') == {'all': {'of': [OWN_OU, {'none': {'of': [term]}}]}}
    if not_folded_into:
        assert condition_of(rules, f'udm:property:users:{not_folded_into}') == OWN_OU
    assert condition_of(rules, f'udm:property:name:{folded_into}') == OWN_OU


def test_unconditional_restriction_of_own_role_is_folded():
    merged, _ = merge(
        {
            'r': [
                {'resource': GROUPS, 'allowActions': ['udm:property:*:write']},
                {'resource': GROUPS, 'allowActions': ['udm:property:users:none']},
            ],
        },
    )
    rules = merged['r']
    assert condition_of(rules, 'udm:property:users:write') == {'none': {'of': [{'expr': '"r" in P.roles'}]}}
    assert condition_of(rules, 'udm:property:name:write') is None


def test_restriction_actions_are_kept_for_older_udm():
    merged, _ = merge(
        {
            'r': [
                {'resource': GROUPS, 'allowActions': ['udm:property:*:write', 'udm:property:users:readonly'], 'condition': {'match': OWN_OU}},
            ],
        },
    )
    assert condition_of(merged['r'], 'udm:property:users:readonly') == OWN_OU


def test_wildcard_restriction_is_expanded_and_folded():
    merged, _ = merge(
        {
            'r': [
                {'resource': GROUPS, 'allowActions': ['udm:property:*:write'], 'condition': {'match': OWN_OU}},
                {'resource': GROUPS, 'allowActions': ['udm:property:*:readonly'], 'condition': {'match': DOMAIN_USERS}},
            ],
        },
    )
    term = {'all': {'of': [{'expr': '"r" in P.roles'}, DOMAIN_USERS]}}
    for prop in MODULES[GROUPS]:
        assert condition_of(merged['r'], f'udm:property:{prop}:write') == {'all': {'of': [OWN_OU, {'none': {'of': [term]}}]}}


def test_unknown_module_keeps_the_wildcard_and_is_reported():
    resource = 'udm:module:unknown/module'
    merged, unexpanded = merge(
        {
            'r': [
                {'resource': resource, 'allowActions': ['udm:property:*:read'], 'condition': {'match': OWN_OU}},
                {'resource': resource, 'allowActions': ['udm:property:secret:none'], 'condition': {'match': DOMAIN_USERS}},
            ],
        },
    )
    assert unexpanded == [('r', resource, 'udm:property:*:read')]
    assert condition_of(merged['r'], 'udm:property:*:read') == OWN_OU


def test_object_actions_are_not_folded():
    merged, _ = merge(
        {
            'r': [
                {'resource': GROUPS, 'allowActions': ['udm:object:read', 'udm:property:*:read'], 'condition': {'match': OWN_OU}},
                {'resource': GROUPS, 'allowActions': ['udm:property:users:none'], 'condition': {'match': DOMAIN_USERS}},
            ],
        },
    )
    assert condition_of(merged['r'], 'udm:object:read') == OWN_OU
