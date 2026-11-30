#!/usr/bin/python3
#
# Univention S4 Connector
#  Create the well-known Samba/AD groups in OpenLDAP
#
# SPDX-FileCopyrightText: 2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

"""
Make sure the well-known groups of Samba/AD exist in OpenLDAP.

The groups of the `Builtin` domain (`S-1-5-32-*`, e.g. `Administrators`) and
the well-known groups of the domain (e.g. `Domain Controllers`) are created by
the Samba provision.  They reach OpenLDAP only by the initial S4 -> UCS
synchronization of the S4 Connector.  If `connector/s4/mapping/group/syncmode`
is already `write` at that point in time (e.g. on UCS@school systems), they are
never created in OpenLDAP.  If the groups are synchronized while
`connector/s4/mapping/sid_to_ucs` is `no` they lack the well-known `sambaSID`.

This script creates the missing groups in OpenLDAP and repairs the Samba
attributes of existing ones, see Bug #46827.
"""

import sys
from argparse import ArgumentParser

import ldap
import ldap.dn
import ldb
from ldap.filter import filter_format
from samba.auth import system_session
from samba.dcerpc import security
from samba.ndr import ndr_unpack
from samba.param import LoadParm
from samba.samdb import SamDB

import univention.admin.modules as udm_modules
import univention.admin.uexceptions
import univention.admin.uldap
from univention.config_registry import ConfigRegistry
from univention.lib import s4
from univention.lib.misc import custom_groupname


SAM_LDB = '/var/lib/samba/private/sam.ldb'
GROUP_TABLE_PREFIX = 'connector/s4/mapping/group/table/'
DEFAULT_SAMBA_GROUP_TYPE = b'2'  # sambaGroupType of groups synchronized by the S4 Connector


def well_known_group_sids(domain_sid):
    """Yield (sid, english name) of all well-known SIDs which may be groups in Samba/AD."""
    for sid, name in s4.well_known_sids.items():
        if sid.startswith('S-1-5-32-'):
            yield sid, name
    for rid, name in s4.well_known_domain_rids.items():
        yield f'{domain_sid}-{rid}', name


def sid_of(msg):
    return str(ndr_unpack(security.dom_sid, msg['objectSid'][0]))


def text(value):
    return value.decode('UTF-8') if isinstance(value, bytes) else str(value)


def values(msg, attr):
    return [text(value) for value in msg[attr]] if attr in msg else []


class WellKnownGroups:
    def __init__(self, ucr, lo, po, samdb, dry_run=False):
        self.ucr = ucr
        self.lo = lo
        self.po = po
        self.samdb = samdb
        self.dry_run = dry_run
        self.s4_base = str(samdb.domain_dn())
        self.ucs_base = ucr['ldap/base']
        # connector/s4/mapping/group/table/<UCS name>=<S4 name>
        self.s4_to_ucs_name = {}
        for key, value in ucr.items():
            if key.startswith(GROUP_TABLE_PREFIX) and value:
                ad_name = value.casefold()
                if ad_name in self.s4_to_ucs_name:
                    self.s4_to_ucs_name[ad_name] = None  # ambiguous reverse mapping
                else:
                    self.s4_to_ucs_name[ad_name] = key[len(GROUP_TABLE_PREFIX):]
        self.group_module = udm_modules.get('groups/group')
        udm_modules.init(lo, po, self.group_module)
        self.problems = 0
        self.ignored_groups = {name.strip().casefold() for name in ucr.get('connector/s4/mapping/group/ignorelist', '').split(',')}

    def log(self, msg):
        print(msg, flush=True)

    # --- lookups -------------------------------------------------------

    def s4_group(self, sid):
        res = self.samdb.search(
            base=self.s4_base,
            scope=ldb.SCOPE_SUBTREE,
            expression=f'(&(objectClass=group)(objectSid={sid}))',
            attrs=['cn', 'sAMAccountName', 'description', 'groupType', 'member', 'objectSid'],
        )
        if len(res) > 1:
            raise ValueError(f'Multiple Samba groups have SID {sid}')
        return res[0] if res else None

    def ucs_by_sid(self, sid):
        return self.lo.search(filter_format('(sambaSID=%s)', [sid]), attr=['cn', 'objectClass'])

    def ucs_group_by_name(self, names):
        expression = '(&(objectClass=univentionGroup)(|%s))' % ''.join(filter_format('(cn=%s)', [name]) for name in names)
        return self.lo.search(expression, attr=['entryUUID', 'objectClass', 'sambaSID', 'sambaGroupType', 'univentionGroupType'])

    def ucs_names(self, s4_msg, english_name):
        account_name = values(s4_msg, 'sAMAccountName')[0]
        # Only the connector's mapped account name is a repair target. The
        # other names let us detect a conflicting group before writing.
        mapped = self.s4_to_ucs_name.get(account_name.casefold(), account_name)
        if mapped is None:
            raise ValueError(f'Multiple UCS groups map to {account_name}, please check the connector mapping table')
        names = [mapped, values(s4_msg, 'cn')[0], custom_groupname(english_name, self.ucr)]
        return list(dict.fromkeys(names))  # unique, keep order

    def ucs_position(self, s4_dn):
        """Map the parent container of the Samba/AD object to OpenLDAP (as the S4 Connector does)."""
        parent = str(s4_dn.parent())
        ucs_parent = parent[: -len(self.s4_base)] + self.ucs_base
        if not self.lo.get(ucs_parent, attr=['objectClass']):
            raise ValueError(f'{s4_dn}: expected OpenLDAP container {ucs_parent} is missing, please check manually')
        return ucs_parent

    def member_sids(self, s4_msg):
        """SIDs of the members of a Samba/AD group (ForeignSecurityPrincipals are skipped like in the S4 Connector)."""
        sids = {}
        for member in values(s4_msg, 'member'):
            if ',cn=foreignsecurityprincipals,' in member.lower():
                continue
            res = self.samdb.search(base=member, scope=ldb.SCOPE_BASE, attrs=['objectSid'])
            if res and 'objectSid' in res[0]:
                sids[sid_of(res[0])] = member
        # objects with this group as primary group are members in OpenLDAP, too (as done by the S4 Connector)
        domain_sid, _, rid = sid_of(s4_msg).rpartition('-')
        if domain_sid == str(self.samdb.get_domain_sid()):
            for msg in self.samdb.search(base=self.s4_base, scope=ldb.SCOPE_SUBTREE, expression=f'(primaryGroupID={int(rid)})', attrs=['objectSid']):
                sids[sid_of(msg)] = str(msg.dn)
        return sids

    def ucs_members(self, s4_msg):
        """Map the members of a Samba/AD group by SID to OpenLDAP users, groups and hosts."""
        users, groups, hosts = [], [], []
        for sid, member in self.member_sids(s4_msg).items():
            found = self.lo.search(filter_format('(sambaSID=%s)', [sid]), attr=['objectClass'])
            if len(found) != 1:
                raise ValueError(f'{s4_msg.dn}: cannot uniquely identify member {member} ({sid}) in OpenLDAP')
            dn, attrs = found[0]
            ocs = {oc.lower() for oc in attrs.get('objectClass', [])}
            if b'univentiongroup' in ocs:
                groups.append(dn)
            elif b'univentionhost' in ocs:
                hosts.append(dn)
            else:
                users.append(dn)
        return users, groups, hosts

    # --- actions -------------------------------------------------------

    def fix_attributes(self, dn, attrs, sid, group_type):
        ml = []
        if b'sambaGroupMapping' not in attrs.get('objectClass', []):
            ml.append(('objectClass', [], [b'sambaGroupMapping']))
        if attrs.get('sambaSID', [b''])[0] != sid.encode('ASCII'):
            ml.append(('sambaSID', attrs.get('sambaSID', []), [sid.encode('ASCII')]))
        if not attrs.get('sambaGroupType'):
            ml.append(('sambaGroupType', [], [DEFAULT_SAMBA_GROUP_TYPE]))
        if not attrs.get('univentionGroupType'):
            ml.append(('univentionGroupType', [], [group_type]))
        self.log(f'  {dn}: set {", ".join(attr for attr, _old, _new in ml)}')
        if not self.dry_run:
            self.lo.modify(dn, ml)

    def create(self, name, s4_msg, sid):
        position = self.ucs_position(s4_msg.dn)
        self.log(f'  create cn={ldap.dn.escape_dn_chars(name)},{position} ({sid})')
        if self.dry_run:
            return
        users, groups, hosts = self.ucs_members(s4_msg)
        pos = univention.admin.uldap.position(self.ucs_base)
        pos.setDn(position)
        group = self.group_module.object(None, self.lo, pos)
        group.open()
        group['name'] = name
        if values(s4_msg, 'description'):
            group['description'] = values(s4_msg, 'description')[0]
        group['adGroupType'] = values(s4_msg, 'groupType')[0]
        group['sambaGroupType'] = DEFAULT_SAMBA_GROUP_TYPE.decode('ASCII')
        group['sambaRID'] = sid.rsplit('-', 1)[1]
        group['users'] = users
        group['nestedGroup'] = groups
        group['hosts'] = hosts
        group.create()

    def run(self, create_missing=True):
        domain_sid = str(self.samdb.get_domain_sid())
        missing = {}  # sid -> (name, s4_msg)
        for sid, english_name in well_known_group_sids(domain_sid):
            s4_msg = self.s4_group(sid)
            if s4_msg is None:
                continue  # not a group in Samba/AD (e.g. a user, or not provisioned)
            s4_cn = values(s4_msg, 'cn')[0]
            if s4_cn.casefold() in self.ignored_groups:
                continue  # includes the pseudo groups owned by the Samba join script
            names = self.ucs_names(s4_msg, english_name)
            by_sid = self.ucs_by_sid(sid)
            if by_sid:
                dn, attrs = by_sid[0]
                if len(by_sid) != 1 or b'univentionGroup' not in attrs['objectClass'] or values(attrs, 'cn')[0].casefold() not in {name.casefold() for name in names}:
                    raise ValueError(f'{sid} ({names[0]}): conflicting OpenLDAP identity at {dn}, please check manually')
                continue

            group_type = values(s4_msg, 'groupType')[0].encode('ASCII')
            existing = self.ucs_group_by_name(names)
            self.log(f'{sid} ({s4_cn}): no object with this SID in OpenLDAP')
            self.problems += 1
            if existing:
                dn, attrs = existing[0]
                expected_dn = f'cn={ldap.dn.escape_dn_chars(names[0])},{self.ucs_position(s4_msg.dn)}'
                # Let LDAP resolve the DN using its matching rules (e.g. CN=Users vs cn=users).
                expected_uuid = self.lo.getAttr(expected_dn, 'entryUUID')
                if len(existing) != 1 or not expected_uuid or attrs.get('entryUUID') != expected_uuid:
                    raise ValueError(f'{sid}: expected {expected_dn}, found {[item[0] for item in existing]}, please check manually')
                for old_sid in values(attrs, 'sambaSID'):
                    if old_sid.rpartition('-')[0] not in {domain_sid, 'S-1-5-32', 'S-1-4'}:
                        raise ValueError(f'{dn}: current SID {old_sid} belongs to another authority, please check manually')
                    if self.samdb.search(base=self.s4_base, expression=f'(objectSid={ldb.binary_encode(old_sid)})', attrs=['objectSid']):
                        raise ValueError(f'{dn}: current SID {old_sid} belongs to another Samba object, please check manually')
                self.fix_attributes(dn, attrs, sid, group_type)
            elif create_missing:
                self.log('  missing in OpenLDAP')
                missing[sid] = (names[0], s4_msg)
            else:
                self.log('  missing, not created as connector/s4/mapping/group/syncmode synchronizes it from Samba/AD')

        # Create groups which are members of other missing groups first,
        # so that all group memberships can be set when creating the groups.
        while missing:
            ready = [sid for sid, (_name, s4_msg) in missing.items() if not missing.keys() & self.member_sids(s4_msg).keys()]
            if not ready:
                raise ValueError(f'Cannot create groups with cyclic membership: {", ".join(missing)}')
            for sid in ready:
                name, s4_msg = missing.pop(sid)
                self.create(name, s4_msg, sid)


def connect_ucs(ucr, binddn, bindpwdfile):
    if not binddn:
        return univention.admin.uldap.getAdminConnection()
    with open(bindpwdfile) as fd:
        bindpw = fd.read().strip()
    lo = univention.admin.uldap.access(
        host=ucr['ldap/master'],
        port=int(ucr.get('ldap/master/port', '7389')),
        base=ucr['ldap/base'],
        binddn=binddn,
        bindpw=bindpw,
    )
    return lo, univention.admin.uldap.position(ucr['ldap/base'])


def main():
    parser = ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument('--binddn', help='DN for the OpenLDAP connection (default: cn=admin)')
    parser.add_argument('--bindpwdfile', help='password file for --binddn')
    parser.add_argument('--dry-run', '--check', action='store_true', help='only report, do not change anything; exit 1 if something needs to be done')
    options, _unknown = parser.parse_known_args()  # join script arguments may contain more options

    ucr = ConfigRegistry()
    ucr.load()

    lp = LoadParm()
    lp.load_default()
    samdb = SamDB(SAM_LDB, session_info=system_session(), lp=lp)
    lo, po = connect_ucs(ucr, options.binddn, options.bindpwdfile)
    udm_modules.update()

    # With 'sync' or 'read' the S4 Connector creates the groups itself, avoid races with it.
    create_missing = ucr.get('connector/s4/mapping/group/syncmode', ucr.get('connector/s4/mapping/syncmode', 'sync')) in ('write', 'none')

    groups = WellKnownGroups(ucr, lo, po, samdb, dry_run=options.dry_run)
    groups.run(create_missing=create_missing)
    if options.dry_run and groups.problems:
        return 1
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, ldap.LDAPError, univention.admin.uexceptions.base) as exc:
        sys.exit(f'Failed to initialize well-known groups: {exc}')
