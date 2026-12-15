#!/usr/share/ucs-test/runner pytest-3 -s
## desc: Performance of creating, searching, modifying and removing 1000 users as delegated OU administrator
## tags: [udm,performance]
## roles: [domaincontroller_master]
## exposure: dangerous
## packages:
##   - univention-directory-manager-tools
## packages-not:
##   - univention-ad-connector

import subprocess
import time

import pytest

from univention.admin import modules
from univention.admin._ucr import configRegistry
from univention.admin.uldap import getAdminConnection, position


pytestmark = pytest.mark.skipif(
    not configRegistry.is_true('directory/manager/web/delegative-administration/enabled'),
    reason='delegative administration not activated',
)

NUMBER_OF_USERS = 1000
USERNAME_PREFIX = 'perf-authz'

# univention.admin.authorization selects the engine with the same variable
ENGINE = 'guardian' if configRegistry.is_true('directory/manager/delegative-administration/guardian') else 'local'

# maximum duration in seconds for each operation on all users,
# about twice the duration measured on a test VM, at least 10 seconds
THRESHOLDS = {
    'local': {
        'create': 110,  # measured 53.6 s
        'search': 10,  # measured 0.7 s
        'modify': 15,  # measured 5.7 s
        'remove': 20,  # measured 9.4 s
    },
    'guardian': {
        'create': 125,  # measured 63.6 s
        # the check request of 1000 found users exceeds the gRPC limit of 4 MB (11.9 MB),
        # because UDM asks for read, none and writeonly of every property
        'search': 10,
        'modify': 25,  # measured 11.8 s
        'remove': 32,  # measured 15.4 s
    },
}


@pytest.fixture
def cleanup_users(ou):
    yield
    lo_admin = getAdminConnection()[0]
    for dn in lo_admin.searchDn(f'(uid={USERNAME_PREFIX}-*)', base=ou.user_default_container):
        lo_admin.delete(dn)
    # creating 1000 users reaches the license limits. we need to update the cache so that followup tests don't block creating objects
    subprocess.check_call(['/usr/share/univention-directory-manager-tools/univention-update-license-cache'])


def measure(durations, name, func):
    start = time.monotonic()
    try:
        return func()
    finally:
        durations[name] = time.monotonic() - start


@pytest.mark.usefixtures('ldap_nosync', 'cleanup_users')
def test_1000_users_as_delegated_ou_admin(ou_admin_connection, ou):
    lo = ou_admin_connection(ou.admin_dn, ou.admin_password)
    users = modules.get('users/user')
    pos = position(lo.base)
    modules.init(lo, pos, users)
    configRegistry['directory/manager/user/primarygroup/update'] = 'false'
    durations = {}

    def create():
        dns = []
        for i in range(NUMBER_OF_USERS):
            username = f'{USERNAME_PREFIX}-{i}'
            pos.setDn(ou.user_default_container)
            user = users.object(None, lo, pos)
            user.open()
            user['username'] = username
            user['firstname'] = f'{username}-firstname'
            user['lastname'] = f'{username}-lastname'
            user['description'] = f'{username}-description'
            user['title'] = f'{username}-title'
            user['phone'] = [f'123-{i}', f'456-{i}']
            user['password'] = 'univention'
            dns.append(user.create())
        return dns

    def search():
        return users.lookup(None, lo, f'(uid={USERNAME_PREFIX}-*)', base=ou.user_default_container)

    def modify():
        for dn in user_dns:
            user = users.object(None, lo, pos, dn)
            user.open()
            user['description'] = 'modified'
            user.modify()

    def remove():
        for dn in user_dns:
            user = users.object(None, lo, pos, dn)
            user.open()
            user.remove()

    user_dns = measure(durations, 'create', create)
    found = measure(durations, 'search', search)
    measure(durations, 'modify', modify)
    measure(durations, 'remove', remove)

    print(f'\nauthorization engine: {ENGINE}')
    for name, duration in durations.items():
        print(f'{name:>6}: {duration:7.1f} s for {NUMBER_OF_USERS} users (threshold {THRESHOLDS[ENGINE][name]} s)')

    assert len(found) == NUMBER_OF_USERS
    assert all(user['description'] for user in found), 'the delegated administrator must read the found users'
    assert not getAdminConnection()[0].searchDn(f'(uid={USERNAME_PREFIX}-*)', base=ou.user_default_container), 'all users must be removed'
    for name, duration in durations.items():
        assert duration < THRESHOLDS[ENGINE][name], f'{name} took {duration:.1f} s, threshold {THRESHOLDS[ENGINE][name]} s ({ENGINE})'
