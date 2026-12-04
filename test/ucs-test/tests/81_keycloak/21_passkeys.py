#!/usr/share/ucs-test/runner /usr/share/ucs-test/playwright -s -l -vv
## desc: Test passkey registration and passkey login in Keycloak
## tags: [keycloak, skip_admember]
## roles: [domaincontroller_master, domaincontroller_backup]
## exposure: dangerous

import json
from collections.abc import Iterator

import pytest
from utils import run_command


@pytest.fixture
def restore_passkey_settings() -> Iterator[None]:
    """Restore the passkey settings of the realm ucs from before the test with "univention-keycloak passkeys"."""
    original = json.loads(run_command(['univention-keycloak', 'passkeys', 'get', '--json']))

    yield

    run_command(['univention-keycloak', 'passkeys', 'enable' if original.get('webAuthnPolicyPasswordlessPasskeysEnabled') else 'disable'])
    run_command(['univention-keycloak', 'passkeys', 'set', '--avoid-same-authenticator-registration' if original['webAuthnPolicyPasswordlessAvoidSameAuthenticatorRegister'] else '--allow-same-authenticator-registration'])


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
