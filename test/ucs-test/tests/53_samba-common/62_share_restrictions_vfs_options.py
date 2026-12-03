#!/usr/share/ucs-test/runner pytest-3 -s -l -vv
## desc: share_restrictions handles Samba options containing colons (VFS parameters)
## exposure: dangerous
## packages:
##  - univention-samba-local-config
##  - univention-printserver
## roles:
##  - domaincontroller_master
##  - domaincontroller_backup
##  - domaincontroller_slave
##  - memberserver
## tags:
##  - skip_admember
## bugs: [59194, 58967]

import os
import subprocess

import pytest


LOCAL_CONFIG_DIR = '/etc/samba/local.config.d'
DENIED_HOST = '192.0.2.1'


@pytest.fixture
def recycle_share(udm, ucr, ldap_base, random_name, wait_for_replication):
    """A share on this host with VFS options (`recycle:*`) set via custom settings"""
    name = random_name()
    udm.create_object(
        'shares/share',
        position='cn=shares,%s' % (ldap_base,),
        name=name,
        host='%(hostname)s.%(domainname)s' % ucr,
        path='/srv/%s' % (name,),
        sambaName=name,
        append={'sambaCustomSettings': [
            '"recycle:repository" "@Recycle"',
            '"recycle:directory_mode" "2770"',
            '"recycle:keeptree" "true"',
        ]},
    )
    wait_for_replication()
    with open(os.path.join('/etc/samba/shares.conf.d', name)) as fd:
        assert 'recycle:directory_mode = 2770' in fd.read()
    return name


def test_share_restrictions_with_vfs_options(recycle_share, ucr):
    ucr.handler_set(['samba/share/%s/hosts/deny=%s' % (recycle_share, DENIED_HOST)])

    proc = subprocess.run(['python3', '-m', 'univention.lib.share_restrictions'], capture_output=True, text=True, check=False)
    print(proc.stdout, proc.stderr)
    assert proc.returncode == 0, proc.stderr
    assert 'DuplicateOptionError' not in proc.stderr

    with open(os.path.join(LOCAL_CONFIG_DIR, '%s.local.config.conf' % (recycle_share,))) as fd:
        content = fd.read()
    assert 'hosts deny = %s' % (DENIED_HOST,) in content


def test_printer_restrictions_with_vfs_share(recycle_share, udm, ucr, ldap_base, random_name, wait_for_replication):
    """
    The cups-printers listener must write the UCR printer restrictions for a new
    printer immediately and remove them again when the printer is deleted,
    even when a share uses VFS options.
    """
    group = random_name()
    ucr.handler_set(['samba/printmode/usergroup/%s=none' % (group,)])
    printer = random_name()
    samba_name = random_name()
    printer_dn = udm.create_object(
        'shares/printer',
        position='cn=printers,%s' % (ldap_base,),
        name=printer,
        spoolHost='%(hostname)s.%(domainname)s' % ucr,
        uri='socket:// 192.0.2.10',
        model='None',
        sambaName=samba_name,
    )
    wait_for_replication()

    # do not wait for cupsd to flush /etc/cups/printers.conf (DirtyCleanInterval)
    filename = os.path.join(LOCAL_CONFIG_DIR, 'printer.%s.local.config.conf' % (printer,))
    assert os.path.exists(filename), 'share_restrictions did not write %s' % (filename,)
    with open(filename) as fd:
        content = fd.read()
    print(content)
    assert '[%s]' % (samba_name,) in content
    assert 'printer name = %s' % (printer,) in content
    assert 'invalid users = @%s' % (group,) in content

    testparm = subprocess.run(['testparm', '-s', '--section-name=%s' % (samba_name,), '--parameter-name=invalid users'], capture_output=True, text=True, check=False)
    assert testparm.stdout.strip() == '@%s' % (group,), testparm

    udm.remove_object('shares/printer', dn=printer_dn)
    wait_for_replication()
    assert not os.path.exists(filename), 'restrictions of the deleted printer are still in %s' % (filename,)
