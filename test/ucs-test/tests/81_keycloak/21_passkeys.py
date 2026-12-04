#!/usr/share/ucs-test/runner /usr/share/ucs-test/playwright -s -l -vv
## desc: Test passkey registration and passkey login in Keycloak
## tags: [keycloak, skip_admember]
## roles: [domaincontroller_master, domaincontroller_backup]
## exposure: dangerous

import json
import re
import time
from collections.abc import Iterator
from datetime import date, timedelta
from types import SimpleNamespace
from typing import Any

import pyotp
import pytest
from keycloak import KeycloakAdmin
from playwright.sync_api import Page, expect
from utils import _, get_portal_tile, keycloak_login, run_command

from univention.config_registry import ConfigRegistry
from univention.testing.udm import UCSTestUDM
from univention.testing.utils import wait_for_listener_replication


@pytest.fixture
def restore_passkey_settings() -> Iterator[None]:
    """Restore the passkey settings of the realm ucs from before the test with "univention-keycloak passkeys"."""
    original = json.loads(run_command(['univention-keycloak', 'passkeys', 'get', '--json']))

    yield

    run_command(['univention-keycloak', 'passkeys', 'enable' if original.get('webAuthnPolicyPasswordlessPasskeysEnabled') else 'disable'])
    run_command(['univention-keycloak', 'passkeys', 'set', '--avoid-same-authenticator-registration' if original['webAuthnPolicyPasswordlessAvoidSameAuthenticatorRegister'] else '--allow-same-authenticator-registration'])


@pytest.fixture
def passkey_portal_entry(ucr_proper: ConfigRegistry) -> Iterator[None]:
    """Activate the portal entry "Register Passkey" with "udm", as documented, and restore its activation state after the test."""
    dn = f"cn=register_passkey,cn=entry,cn=portals,cn=univention,{ucr_proper['ldap/base']}"
    original = 'activated: TRUE' in run_command(['udm', 'portals/entry', 'list', '--filter', 'cn=register_passkey'])
    run_command(['udm', 'portals/entry', 'modify', '--dn', dn, '--set', 'activated=TRUE'])
    wait_for_listener_replication()

    yield

    run_command(['udm', 'portals/entry', 'modify', '--dn', dn, '--set', f'activated={"TRUE" if original else "FALSE"}'])
    wait_for_listener_replication()


class VirtualAuthenticator:
    """
    Virtual passkey authenticator of Chromium, because Playwright 1.42 has no API for passkeys.

    It confirms every passkey request without user interaction, also the passkey autofill of the login page.
    """

    def __init__(self, page: Page) -> None:
        self.cdp = page.context.new_cdp_session(page)
        self.cdp.send('WebAuthn.enable', {'enableUI': False})
        options = {
            'protocol': 'ctap2',
            'transport': 'internal',
            'hasResidentKey': True,
            'hasUserVerification': True,
            'isUserVerified': True,
            'automaticPresenceSimulation': True,
        }
        self.authenticator_id = self.cdp.send('WebAuthn.addVirtualAuthenticator', {'options': options})['authenticatorId']

    def get_credentials(self) -> list[dict[str, Any]]:
        return self.cdp.send('WebAuthn.getCredentials', {'authenticatorId': self.authenticator_id})['credentials']

    def add_credentials(self, credentials: list[dict[str, Any]]) -> None:
        for credential in credentials:
            self.cdp.send('WebAuthn.addCredential', {'authenticatorId': self.authenticator_id, 'credential': credential})

    def clear_credentials(self) -> None:
        self.cdp.send('WebAuthn.clearCredentials', {'authenticatorId': self.authenticator_id})


def portal_session_username(page: Page, portal_config: SimpleNamespace) -> str | None:
    """Return the user of the portal session, to check that a login signed in the expected user."""
    response = page.request.get(f'https://{portal_config.fqdn}/univention/get/session-info')
    if not response.ok:
        return None
    return response.json()['result'].get('username')


def open_portal_and_click_oidc_login_tile(page: Page, portal_config: SimpleNamespace) -> None:
    page.goto(portal_config.url)
    get_portal_tile(page, portal_config.sso_oidc_login_tile, portal_config).click()
    page.wait_for_load_state('networkidle')


def register_passkey_from_portal(page: Page) -> None:
    """Register a passkey through the portal entry "Register Passkey" of a logged-in user."""
    page.once('dialog', lambda dialog: dialog.accept('ucs-test passkey'))
    page.get_by_role('button', name=_('Menu')).click()
    page.get_by_role('button', name=_('User settings')).click()
    page.get_by_role('link', name=_('Register Passkey')).click()
    expect(page).to_have_url(re.compile(r'execution=webauthn-register-passwordless'))
    page.wait_for_load_state()
    page.locator('#registerWebAuthn').click()
    page.wait_for_url(re.compile(r'/univention/portal/'))


def keycloak_passkey_login(page: Page, portal_config: SimpleNamespace, authenticator: VirtualAuthenticator, credentials: list[dict[str, Any]]) -> None:
    """Sign in to the portal with the button "Sign in with Passkey" of the Keycloak login page."""
    # with the passkey, the passkey autofill would sign in before the button is clicked, so add it after the page is loaded
    authenticator.clear_credentials()
    open_portal_and_click_oidc_login_tile(page, portal_config)
    button = page.locator('#authenticateWebAuthnButton')
    expect(button, 'button "Sign in with Passkey" not visible').to_be_visible()
    authenticator.add_credentials(credentials)
    button.click()


def keycloak_error_message(page: Page) -> str:
    error = page.locator('#kc-error-message .pf-c-alert__title')
    expect(error, 'Keycloak error page not visible').to_be_visible()
    return error.inner_text()


def keycloak_totp_setup(page: Page) -> pyotp.TOTP:
    """Set up the one-time password on the Keycloak page "Mobile Authenticator Setup" and return the generator of the codes."""
    page.locator('#mode-manual').click()
    secret = page.locator('#kc-totp-secret-key')
    expect(secret).to_be_visible()
    totp = pyotp.TOTP(secret.inner_text().replace(' ', ''))
    page.locator('#totp').fill(totp.now())
    page.locator('#saveTOTPBtn').click()
    return totp


def keycloak_totp_login(page: Page, totp: pyotp.TOTP) -> None:
    otp = page.locator('#otp')
    expect(otp, 'one-time code input not visible').to_be_visible()
    # use the code of the next period, the code used for the setup is invalid after its use
    otp.fill(totp.at(int(time.time()), counter_offset=1))
    page.locator('#kc-login').click()


@pytest.fixture
def twofa_group(udm: UCSTestUDM, keycloak_admin_connection: KeycloakAdmin) -> Iterator[str]:
    """
    Enable 2FA for a new group with "univention-keycloak 2fa enable", as documented.

    "univention-keycloak" has no command to disable 2FA, so the cleanup removes the 2FA configuration from Keycloak.
    """
    if keycloak_admin_connection is None:
        pytest.skip('needs /etc/keycloak.secret to remove the 2FA configuration')
    connection = keycloak_admin_connection
    group_dn, group_name = udm.create_group()
    browser_flow = connection.get_realm('ucs')['browserFlow']
    flows_before = {flow['alias'] for flow in connection.get_authentication_flows()}
    roles_before = {role['name'] for role in connection.get_realm_roles()}
    groups_before = {group['name'] for group in connection.get_groups()}
    ldap_provider_id = connection.get_components(query={'name': 'ldap-provider', 'type': 'org.keycloak.storage.UserStorageProvider'})[0]['id']
    mapper_query = {'parent': ldap_provider_id, 'name': 'univention-groups', 'type': 'org.keycloak.storage.ldap.mappers.LDAPStorageMapper'}
    mappers_before = connection.get_components(query=mapper_query)

    run_command(['univention-keycloak', '2fa', 'enable', '--group-2fa', group_name])

    yield group_dn

    connection.update_realm('ucs', {'browserFlow': browser_flow})
    for flow in connection.get_authentication_flows():
        if flow['alias'] not in flows_before:
            connection.delete_authentication_flow(flow['id'])
    for role in connection.get_realm_roles():
        if role['name'] not in roles_before:
            connection.delete_realm_role(role['name'])
    for group in connection.get_groups():
        if group['name'] not in groups_before:
            connection.delete_group(group['id'])
    for mapper in connection.get_components(query=mapper_query):
        connection.delete_component(mapper['id'])
    for mapper in mappers_before:
        connection.create_component({key: value for key, value in mapper.items() if key != 'id'})


@pytest.mark.usefixtures('restore_passkey_settings')
def test_passkeys_cli():
    run_command(['univention-keycloak', 'passkeys', 'disable'])
    run_command(['univention-keycloak', 'passkeys', 'set', '--allow-same-authenticator-registration'])

    run_command(['univention-keycloak', 'passkeys', 'enable'])
    policy = json.loads(run_command(['univention-keycloak', 'passkeys', 'get', '--json']))
    assert policy['webAuthnPolicyPasswordlessPasskeysEnabled'] is True
    assert policy['webAuthnPolicyPasswordlessAvoidSameAuthenticatorRegister'] is True

    run_command(['univention-keycloak', 'passkeys', 'set', '--allow-same-authenticator-registration'])
    run_command(['univention-keycloak', 'passkeys', 'enable'])
    policy = json.loads(run_command(['univention-keycloak', 'passkeys', 'get', '--json']))
    assert policy['webAuthnPolicyPasswordlessPasskeysEnabled'] is True
    assert policy['webAuthnPolicyPasswordlessAvoidSameAuthenticatorRegister'] is False

    run_command(['univention-keycloak', 'passkeys', 'disable'])
    policy = json.loads(run_command(['univention-keycloak', 'passkeys', 'get', '--json']))
    assert policy['webAuthnPolicyPasswordlessPasskeysEnabled'] is False
    assert policy['webAuthnPolicyPasswordlessAvoidSameAuthenticatorRegister'] is False

    run_command(['univention-keycloak', 'passkeys', 'enable'])
    policy = json.loads(run_command(['univention-keycloak', 'passkeys', 'get', '--json']))
    assert policy['webAuthnPolicyPasswordlessPasskeysEnabled'] is True
    assert policy['webAuthnPolicyPasswordlessAvoidSameAuthenticatorRegister'] is True

    run_command(['univention-keycloak', 'passkeys', 'disable'])
    run_command(['univention-keycloak', 'passkeys', 'enable', '--allow-same-authenticator-registration'])
    policy = json.loads(run_command(['univention-keycloak', 'passkeys', 'get', '--json']))
    assert policy['webAuthnPolicyPasswordlessPasskeysEnabled'] is True
    assert policy['webAuthnPolicyPasswordlessAvoidSameAuthenticatorRegister'] is False


@pytest.mark.usefixtures('restore_passkey_settings', 'passkey_portal_entry')
def test_passkey_login(tracing_page: Page, udm: UCSTestUDM, portal_config: SimpleNamespace, keycloak_config: SimpleNamespace):
    page = tracing_page
    run_command(['univention-keycloak', 'passkeys', 'enable'])
    _dn, username = udm.create_user(password='univention')
    authenticator = VirtualAuthenticator(page)

    open_portal_and_click_oidc_login_tile(page, portal_config)
    keycloak_login(page, keycloak_config, username, 'univention')
    page.wait_for_url(re.compile(r'/univention/portal/'))
    assert portal_session_username(page, portal_config) == username
    register_passkey_from_portal(page)
    credentials = authenticator.get_credentials()
    assert len(credentials) == 1

    page.context.clear_cookies()
    keycloak_passkey_login(page, portal_config, authenticator, credentials)
    page.wait_for_url(re.compile(r'/univention/portal/'))
    assert portal_session_username(page, portal_config) == username

    page.context.clear_cookies()
    # the passkey autofill would sign in with a stored passkey before the password is entered, so remove the passkey
    authenticator.clear_credentials()
    open_portal_and_click_oidc_login_tile(page, portal_config)
    keycloak_login(page, keycloak_config, username, 'univention')
    page.wait_for_url(re.compile(r'/univention/portal/'))
    assert portal_session_username(page, portal_config) == username

    run_command(['univention-keycloak', 'passkeys', 'disable'])
    page.context.clear_cookies()
    # a still active passkey autofill would sign in with this passkey
    authenticator.add_credentials(credentials)
    open_portal_and_click_oidc_login_tile(page, portal_config)
    expect(page.locator('#username')).to_be_visible()
    expect(page.locator('#username')).not_to_have_attribute('autocomplete', 'username webauthn')
    expect(page.locator('#authenticateWebAuthnButton')).to_have_count(0)

    run_command(['univention-keycloak', 'passkeys', 'enable'])
    page.context.clear_cookies()
    keycloak_passkey_login(page, portal_config, authenticator, credentials)
    page.wait_for_url(re.compile(r'/univention/portal/'))
    assert portal_session_username(page, portal_config) == username


@pytest.mark.usefixtures('restore_passkey_settings', 'passkey_portal_entry')
def test_passkey_login_fails_for_rejected_accounts(
    tracing_page: Page,
    udm: UCSTestUDM,
    portal_config: SimpleNamespace,
    keycloak_config: SimpleNamespace,
    keycloak_admin_connection: KeycloakAdmin,
    subtests,
):
    if keycloak_admin_connection is None:
        pytest.skip('needs /etc/keycloak.secret to clear the user cache of Keycloak')
    page = tracing_page
    run_command(['univention-keycloak', 'passkeys', 'enable'])
    dn, username = udm.create_user(password='univention')
    authenticator = VirtualAuthenticator(page)

    open_portal_and_click_oidc_login_tile(page, portal_config)
    keycloak_login(page, keycloak_config, username, 'univention')
    page.wait_for_url(re.compile(r'/univention/portal/'))
    assert portal_session_username(page, portal_config) == username
    register_passkey_from_portal(page)
    credentials = authenticator.get_credentials()
    assert len(credentials) == 1

    account_states = [
        ('disabled', {'disabled': '1'}, {'disabled': '0'}, 'The account is disabled.'),
        ('expired', {'userexpiry': (date.today() - timedelta(days=1)).isoformat()}, {'set': {'userexpiry': ''}}, 'The account has expired.'),
        ('locked', {'locked': '1'}, {'locked': '0'}, 'The account is locked.'),
    ]
    for account_state, change, reset, message in account_states:
        with subtests.test(msg=account_state):
            udm.modify_object('users/user', dn=dn, **change)
            # Keycloak caches the LDAP users for 5 minutes (documented known issue), so clear the cache instead of waiting
            keycloak_admin_connection.clear_user_cache()
            try:
                page.context.clear_cookies()
                keycloak_passkey_login(page, portal_config, authenticator, credentials)
                assert keycloak_error_message(page) == _(message)
            finally:
                udm.modify_object('users/user', dn=dn, **reset)

    with subtests.test(msg='deleted'):
        udm.remove_object('users/user', dn=dn)
        keycloak_admin_connection.clear_user_cache()
        page.context.clear_cookies()
        error = page.get_by_text(_('Unknown user authenticated by the Passkey.'))
        try:
            keycloak_passkey_login(page, portal_config, authenticator, credentials)
            expect(error).to_be_visible()
        finally:
            # the virtual authenticator answers the passkey autofill of the login page again, so remove the passkey to stop repeated logins
            authenticator.clear_credentials()
        page.wait_for_load_state('networkidle')
        expect(error).to_be_visible()


@pytest.mark.usefixtures('restore_passkey_settings', 'passkey_portal_entry')
def test_passkey_login_with_2fa_activated(tracing_page: Page, twofa_group: str, udm: UCSTestUDM, portal_config: SimpleNamespace, keycloak_config: SimpleNamespace):
    page = tracing_page
    run_command(['univention-keycloak', 'passkeys', 'enable'])
    _dn, username = udm.create_user(password='univention', groups=[twofa_group])
    authenticator = VirtualAuthenticator(page)

    open_portal_and_click_oidc_login_tile(page, portal_config)
    keycloak_login(page, keycloak_config, username, 'univention')
    totp = keycloak_totp_setup(page)
    page.wait_for_url(re.compile(r'/univention/portal/'))
    assert portal_session_username(page, portal_config) == username
    register_passkey_from_portal(page)
    credentials = authenticator.get_credentials()
    assert len(credentials) == 1

    page.context.clear_cookies()
    # the passkey autofill would sign in with a stored passkey before the password is entered, so remove the passkey
    authenticator.clear_credentials()
    open_portal_and_click_oidc_login_tile(page, portal_config)
    keycloak_login(page, keycloak_config, username, 'univention')
    keycloak_totp_login(page, totp)
    page.wait_for_url(re.compile(r'/univention/portal/'))
    assert portal_session_username(page, portal_config) == username

    page.context.clear_cookies()
    keycloak_passkey_login(page, portal_config, authenticator, credentials)
    page.wait_for_url(re.compile(r'/univention/portal/'))
    assert portal_session_username(page, portal_config) == username
