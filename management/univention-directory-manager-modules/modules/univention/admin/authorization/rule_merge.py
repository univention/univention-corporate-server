#!/usr/bin/python3
# SPDX-FileCopyrightText: 2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only
"""
Merge the generated rules of all DSL files into Cerbos role policy rules.

Cerbos requires the conditions of all rules of a role policy that match an
action, so two rules for the same action restrict each other instead of adding
up. This applies to identical action names and to a property wildcard such as
``udm:property:*:read`` next to ``udm:property:users:read``. Therefore every
concrete action must occur in exactly one rule per role and resource:

1. Grants are collected per (resource, action) over all DSL files, alternative
   conditions are ORed.
2. Property wildcards are expanded into the properties of the UDM module, so
   that wildcard and explicit grants of the same property are ORed as well.
3. The restrictions ``none``, ``writeonly`` and ``readonly`` of all roles are
   folded into the conditions of the ``read`` and ``write`` actions. A
   restriction applies to all roles of a principal. UDM then only needs to ask
   for ``read`` and ``write``. The restriction actions are kept, so that an
   older UDM, which evaluates them itself, still works with these policies.
4. Actions with identical conditions are grouped into one rule.
"""

import yaml


RESTRICTIONS = {
    'read': ('none', 'writeonly'),
    'write': ('none', 'readonly'),
}


def _alternatives(match):
    """Return the ORed alternatives of a condition, or None for an unconditional rule."""
    if match is None:
        return None
    if set(match) == {'any'} and set(match['any']) == {'of'}:
        return list(match['any']['of'])
    return [match]


def _add_alternatives(grants, key, alternatives):
    """OR alternatives into a grant. None means unconditional and absorbs all alternatives."""
    if key in grants and grants[key] is None:
        return
    if alternatives is None:
        grants[key] = None
        return
    current = grants.setdefault(key, [])
    for alternative in alternatives:
        if alternative not in current:
            current.append(alternative)


def _condition(alternatives):
    if alternatives is None:
        return None
    return alternatives[0] if len(alternatives) == 1 else {'any': {'of': alternatives}}


def _split_property_action(action):
    """Return (property, permission) of a UDM property action, else None."""
    parts = action.split(':')
    if len(parts) == 4 and parts[:2] == ['udm', 'property']:
        return parts[2], parts[3]
    return None


def collect_grants(rules):
    """Collect the rules of one role into (resource, action) -> alternatives."""
    grants = {}
    for rule in rules:
        alternatives = _alternatives(rule.get('condition', {}).get('match'))
        for action in rule['allowActions']:
            _add_alternatives(grants, (rule['resource'], action), alternatives)
    return grants


def expand_property_wildcards(grants, module_properties):
    """
    Replace property wildcards by the properties of the UDM module.

    `module_properties(resource)` returns the property names of the module, or
    None if the module is unknown. Wildcards of unknown modules stay unchanged
    and are returned, so that the caller can report them.
    """
    unexpanded = []
    for resource, action in sorted(grants):
        split = _split_property_action(action)
        if not split or split[0] != '*':
            continue
        properties = module_properties(resource)
        if properties is None:
            unexpanded.append((resource, action))
            continue
        alternatives = grants.pop((resource, action))
        for prop in properties:
            _add_alternatives(grants, (resource, f'udm:property:{prop}:{split[1]}'), alternatives)
    return unexpanded


def collect_restrictions(role_grants):
    """Return (resource, property, permission) -> conditions of all roles restricting the property."""
    restrictions = {}
    for role, grants in sorted(role_grants.items()):
        member = {'expr': f'"{role}" in P.roles'}
        for (resource, action), alternatives in grants.items():
            split = _split_property_action(action)
            if not split or split[1] not in ('none', 'readonly', 'writeonly'):
                continue
            condition = _condition(alternatives)
            term = member if condition is None else {'all': {'of': [member, condition]}}
            terms = restrictions.setdefault((resource, split[0], split[1]), [])
            if term not in terms:
                terms.append(term)
    return restrictions


def fold_restrictions(grants, restrictions):
    """Return (resource, action) -> final condition, with the restrictions folded into read and write."""
    conditions = {}
    for (resource, action), alternatives in grants.items():
        condition = _condition(alternatives)
        split = _split_property_action(action)
        if split and split[1] in RESTRICTIONS:
            terms = []
            for prop in (split[0], '*') if split[0] != '*' else ('*',):
                for permission in RESTRICTIONS[split[1]]:
                    for term in restrictions.get((resource, prop, permission), []):
                        if term not in terms:
                            terms.append(term)
            if terms:
                block = {'none': {'of': terms}}
                condition = block if condition is None else {'all': {'of': [condition, block]}}
        conditions[(resource, action)] = condition
    return conditions


def group_rules(conditions, action_sort_key=None):
    """Group actions with identical resource and condition into Cerbos rules."""
    grouped = {}
    for (resource, action), condition in conditions.items():
        key = (resource, yaml.safe_dump(condition, sort_keys=True))
        grouped.setdefault(key, {'resource': resource, 'condition': condition, 'actions': []})['actions'].append(action)

    rules = []
    for group in sorted(grouped.values(), key=lambda g: (g['resource'], yaml.safe_dump(g['condition'], sort_keys=True))):
        rule = {
            'resource': group['resource'],
            'allowActions': sorted(group['actions'], key=action_sort_key),
        }
        if group['condition'] is not None:
            rule['condition'] = {'match': group['condition']}
        rules.append(rule)
    return rules


def merge_role_rules(role_rules, module_properties, action_sort_key=None):
    """
    Merge the rules of all roles, see the module documentation.

    Returns ({role: rules}, unexpanded), where unexpanded lists the
    (role, resource, action) wildcards of unknown modules.
    """
    role_grants = {role: collect_grants(rules) for role, rules in role_rules.items()}
    unexpanded = []
    for role, grants in sorted(role_grants.items()):
        unexpanded.extend((role, resource, action) for resource, action in expand_property_wildcards(grants, module_properties))
    restrictions = collect_restrictions(role_grants)
    merged = {role: group_rules(fold_restrictions(grants, restrictions), action_sort_key) for role, grants in role_grants.items()}
    return merged, unexpanded
