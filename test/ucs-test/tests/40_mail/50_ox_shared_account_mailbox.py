#!/usr/share/ucs-test/runner pytest-3 -s -l -vvv
## desc: Mail server accepts mail for and provides the mailbox of OX App Suite shared accounts
## bugs: [60293]
## tags: [apptest]
## exposure: dangerous
## packages:
##  - univention-mail-server
##  - univention-mail-postfix
##  - univention-mail-dovecot

import os
import subprocess
import time

import ldap.schema
import pytest

import univention.testing.strings as uts
from univention.admin.uexceptions import noObject
from univention.testing import utils

from essential.mail import file_search_mail, get_dovecot_maildir, send_mail


SHARED_ACCOUNT_OC = 'oxSharedAccount'


def schema_has_shared_account_oc(lo):
    """`oxSharedAccount` is defined by the LDAP schema of the OX Connector app."""
    return lo.get_schema().get_obj(ldap.schema.ObjectClass, SHARED_ACCOUNT_OC) is not None


@pytest.fixture(scope='module')
def lo():
    lo = utils.get_ldap_connection(admin_uldap=True)
    if not schema_has_shared_account_oc(lo):
        pytest.skip('LDAP schema does not define objectClass %s (OX Connector not installed)' % (SHARED_ACCOUNT_OC,))
    return lo


@pytest.fixture
def mail_domain(udm, ucr):
    domain = '%s.%s' % (uts.random_name(), uts.random_name())
    udm.create_object('mail/domain', position='cn=domain,cn=mail,%(ldap/base)s' % ucr, set={'name': domain})
    return domain


@pytest.fixture
def mailbox_rename_delete(ucr):
    ucr.handler_set(['mail/dovecot/mailbox/rename=yes', 'mail/dovecot/mailbox/delete=yes'])
    utils.restart_listener()
    yield
    ucr.revert_to_original_registry()
    utils.restart_listener()


@pytest.fixture
def shared_account(lo, ucr, mail_domain):
    """Create an OX shared account (as the oxmail/shared_account UDM module of the OX Connector does), no user"""
    name = uts.random_name()
    address = '%s@%s' % (name, mail_domain)
    dn = 'cn=%s,%s' % (name, ucr['ldap/base'])
    lo.add(dn, [
        ('objectClass', [b'top', SHARED_ACCOUNT_OC.encode('ASCII')]),
        ('cn', [name.encode('UTF-8')]),
        ('displayName', [name.encode('UTF-8')]),
        ('mailPrimaryAddress', [address.encode('UTF-8')]),
    ])
    utils.wait_for_listener_replication()
    try:
        yield dn, address
    finally:
        try:
            lo.delete(dn)
        except noObject:
            pass
        utils.wait_for_listener_replication()


def postfix_virtual_mailbox_lookup(address):
    return subprocess.run(['postmap', '-q', address, 'ldap:/etc/postfix/ldap.virtual_mailbox'], stdout=subprocess.PIPE, text=True).stdout.strip()


def dovecot_user_exists(address):
    subprocess.call(['doveadm', 'auth', 'cache', 'flush'])
    rc = subprocess.call(['doveadm', 'user', address])
    return rc == 0


def wait_for(check, timeout=30):
    for _ in range(timeout):
        if check():
            return True
        time.sleep(1)
    return check()


def test_shared_account_mailbox(lo, mailbox_rename_delete, shared_account):
    dn, address = shared_account

    # Postfix must accept mail for the shared account ...
    assert postfix_virtual_mailbox_lookup(address) == address, 'Postfix: %s not found in virtual mailbox table' % (address,)
    # ... and Dovecot must know it
    assert dovecot_user_exists(address), 'Dovecot: userdb lookup for %s failed' % (address,)
    # the listener created the mailbox
    maildir = get_dovecot_maildir(address)
    assert wait_for(lambda: os.path.isdir(maildir)), 'mailbox %s of shared account was not created' % (maildir,)

    # deliver a mail (an unknown recipient raises SMTPRecipientsRefused)
    token = 'bug60293 %s' % (uts.random_string(),)
    assert send_mail(recipients=address, msg=token, idstring=token) == {}
    assert file_search_mail(tokenlist=[token], mail_address=address, timeout=60), 'mail to %s was not delivered' % (address,)

    # change the address: mailbox is renamed
    new_address = '%s@%s' % (uts.random_name(), address.split('@', 1)[1])
    lo.modify(dn, [('mailPrimaryAddress', [address.encode('UTF-8')], [new_address.encode('UTF-8')])])
    utils.wait_for_listener_replication()
    assert postfix_virtual_mailbox_lookup(new_address) == new_address
    assert not postfix_virtual_mailbox_lookup(address)
    assert dovecot_user_exists(new_address)
    assert wait_for(lambda: os.path.isdir(get_dovecot_maildir(new_address))), 'mailbox was not renamed'
    assert not os.path.exists(maildir), 'old mailbox %s still exists' % (maildir,)
    assert file_search_mail(tokenlist=[token], mail_address=new_address, timeout=10), 'mail was not moved to renamed mailbox'

    # remove the shared account: mailbox is removed (mail/dovecot/mailbox/delete=yes)
    lo.delete(dn)
    utils.wait_for_listener_replication()
    assert not postfix_virtual_mailbox_lookup(new_address)
    assert not dovecot_user_exists(new_address)
    assert wait_for(lambda: not os.path.exists(get_dovecot_maildir(new_address))), 'mailbox of removed shared account still exists'
