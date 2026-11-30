#!/usr/share/ucs-test/runner pytest-3 -s -vv
## desc: The S4 join helper creates missing groups and repairs Samba attributes in place
## exposure: dangerous
## roles:
##  - domaincontroller_master
## packages:
##  - univention-s4-connector
##  - univention-samba4
## bugs:
##  - 46827

import subprocess
from contextlib import ExitStack
from importlib import import_module

import ldb
import pytest
from samba.auth import system_session
from samba.dcerpc import security
from samba.ndr import ndr_unpack
from samba.param import LoadParm
from samba.samdb import SamDB

import univention.admin.modules
import univention.admin.uldap
from univention.config_registry import ConfigRegistry, handler_set, handler_unset
from univention.testing import strings, utils

import s4connector


@pytest.mark.skipif(not s4connector.connector_running_on_this_host(), reason='S4 Connector not configured')
def test_create_and_repair_group(udm, monkeypatch):
    monkeypatch.syspath_prepend('/usr/share/univention-s4-connector')
    helper = import_module('create_well_known_groups')
    ucr = ConfigRegistry()
    ucr.load()
    mode = ucr.get('connector/s4/mapping/group/syncmode', ucr.get('connector/s4/mapping/syncmode', 'sync'))
    if mode not in ('sync', 'write'):
        pytest.skip('Creating the test group requires UCS to Samba group synchronization')
    lp = LoadParm()
    lp.load_default()
    samdb = SamDB(helper.SAM_LDB, session_info=system_session(), lp=lp)
    lo, po = univention.admin.uldap.getAdminConnection()
    univention.admin.modules.update()
    groups = helper.WellKnownGroups(ucr, lo, po, samdb)

    name = 'bug46827-' + strings.random_name()
    ucs_dn, _ = udm.create_group(name=name, position=f'cn=users,{lo.base}', adGroupType='-2147483646', wait_for=True)
    (ad,) = samdb.search(base=samdb.domain_dn(), expression=f'(&(objectClass=group)(sAMAccountName={name}))', attrs=['objectSid'])
    ad_dn = str(ad.dn)
    sid = str(ndr_unpack(security.dom_sid, ad['objectSid'][0]))

    # Keep replication enabled for every object except this disposable test group.
    prefix = f'connector/s4/mapping/ignoresubtree/{name}'
    keys = [f'{prefix}/s4', f'{prefix}/ucs']
    assert all(key not in ucr for key in keys)
    with ExitStack() as cleanup:
        cleanup.callback(s4connector.restart_s4connector)
        cleanup.callback(handler_unset, keys)
        handler_set([f'{keys[0]}={ad_dn}', f'{keys[1]}={ucs_dn}'])
        s4connector.restart_s4connector()
        # Drain the disposable group's deletion events before restoring the mapping.
        cleanup.callback(s4connector.wait_for_sync)
        cleanup.callback(utils.wait_for_listener_replication)

        cleanup.callback(samdb.delete, ad_dn)
        cleanup.callback(subprocess.check_call, ['udm', 'groups/group', 'remove', '--dn', ucs_dn, '--ignore_not_exists'])
        ad = samdb.search(base=ad_dn, scope=ldb.SCOPE_BASE, attrs=['uSNChanged'])[0]
        udm.remove_object('groups/group', dn=ucs_dn)
        assert not lo.get(ucs_dn)
        assert not lo.searchDn(f'(sambaSID={sid})')
        # Exercise the installed helper on our own domain SID, leaving the builtins alone.
        monkeypatch.setattr(helper, 'well_known_group_sids', lambda _domain_sid: [(sid, name)])

        groups.run(create_missing=True)
        samba_attrs = ['sambaSID', 'sambaGroupType', 'univentionGroupType']
        attrs = [*samba_attrs, 'objectClass', 'gidNumber', 'entryUUID']
        created = lo.get(ucs_dn, attr=attrs, required=True)
        assert created['sambaSID'] == [sid.encode('ASCII')]
        assert created['sambaGroupType'] == [b'2']
        assert created['univentionGroupType'] == [b'-2147483646']
        assert b'sambaGroupMapping' in created['objectClass']

        lo.modify(ucs_dn, [(attr, created[attr], []) for attr in samba_attrs] + [('objectClass', [b'sambaGroupMapping'], [])])
        # A group matching only the AD display name must not receive the mapped group's SID.
        with monkeypatch.context() as mapping:
            mapping.setitem(groups.s4_to_ucs_name, name.casefold(), name + '-mapped')
            with pytest.raises(ValueError, match='expected'):
                groups.run(create_missing=False)
        assert not lo.getAttr(ucs_dn, 'sambaSID')
        groups.run(create_missing=False)
        groups.run(create_missing=True)
        repaired = lo.get(ucs_dn, attr=attrs, required=True)
        for attr in [*samba_attrs, 'gidNumber', 'entryUUID']:
            assert repaired[attr] == created[attr], attr
        assert set(repaired['objectClass']) == set(created['objectClass'])
        assert samdb.search(base=ad_dn, scope=ldb.SCOPE_BASE, attrs=['uSNChanged'])[0]['uSNChanged'][0] == ad['uSNChanged'][0]
