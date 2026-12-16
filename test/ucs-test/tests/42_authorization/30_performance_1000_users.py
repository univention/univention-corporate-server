#!/usr/share/ucs-test/runner pytest-3 -s
## desc: Performance of creating, searching, modifying and removing 1000 users as delegated OU administrator, with an admin baseline
## tags: [udm,performance]
## roles: [domaincontroller_master]
## exposure: dangerous
## packages:
##   - univention-directory-manager-tools
## packages-not:
##   - univention-ad-connector

import subprocess
import time
from pathlib import Path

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
ENGINE_LABELS = {'guardian': 'univention-guardian', 'local': 'local guardian'}

# fetch-results in test/utils/utils-local.sh copies /root/artifacts to Jenkins for the plots
ARTIFACTS_DIR = Path('/root/artifacts')
OPERATIONS = ('create', 'search', 'modify', 'remove')

# maximum duration in seconds for each operation on all users,
# about twice the duration measured on a test VM, at least 10 seconds.
# Compared with the baseline (Guardian, 2026-12-16):
# - create is mostly UDM and LDAP work, authorization adds about 12 %.
# - modify and remove have the largest overhead, about 10 s each:
#   modify()/remove() ask Cerbos twice (read, then modify/remove), and the actor is read from LDAP for every check.
# - search is 8 times slower, but only 2 s in absolute terms.
THRESHOLDS = {
    'baseline': {
        'create': 95,  # measured 46.9 s
        'search': 10,  # measured 0.3 s
        'modify': 10,  # measured 2.1 s
        'remove': 14,  # measured 6.9 s
    },
    'local': {
        'create': 110,  # measured 53.6 s
        'search': 10,  # measured 0.7 s
        'modify': 15,  # measured 5.7 s
        'remove': 20,  # measured 9.4 s
    },
    'guardian': {
        'create': 110,  # measured 53.2 s
        'search': 10,  # measured 2.2 s
        'modify': 24,  # measured 11.7 s
        'remove': 34,  # measured 17.0 s
    },
}


RESULTS = {}


@pytest.fixture(scope='module', autouse=True)
def plot_files():
    """Write one CSV file per operation with the durations of both tests and the threshold, for the Jenkins plot plugin."""
    yield
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    for name in OPERATIONS:
        values = [RESULTS.get(ENGINE, {}).get(name), RESULTS.get('baseline', {}).get(name)]
        row = [f'{value:.1f}' if value is not None else '' for value in values] + [str(THRESHOLDS[ENGINE][name])]
        (ARTIFACTS_DIR / f'udm-authorization-performance-{name}.csv').write_text(
            f'{ENGINE_LABELS[ENGINE]} {name},baseline {name},threshold {name}\n{",".join(row)}\n',
        )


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


def run_operations(lo, ou):
    """Create, search, modify and remove the users with the connection and return the durations and the found users."""
    modules.update()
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

    assert len(found) == NUMBER_OF_USERS
    assert all(user['description'] for user in found), 'the found users must be readable'
    assert not getAdminConnection()[0].searchDn(f'(uid={USERNAME_PREFIX}-*)', base=ou.user_default_container), 'all users must be removed'
    return durations


def check_durations(durations, key, title):
    RESULTS[key] = durations
    print(f'\n{title}')
    for name, duration in durations.items():
        print(f'{name:>6}: {duration:7.1f} s for {NUMBER_OF_USERS} users (threshold {THRESHOLDS[key][name]} s)')
    for name, duration in durations.items():
        assert duration < THRESHOLDS[key][name], f'{name} took {duration:.1f} s, threshold {THRESHOLDS[key][name]} s ({key})'


@pytest.mark.usefixtures('ldap_nosync', 'cleanup_users')
def test_1000_users_as_admin_baseline(ou):
    """Baseline without authorization checks for comparison with the delegated OU admin."""
    durations = run_operations(getAdminConnection()[0], ou)
    check_durations(durations, 'baseline', 'baseline: admin connection without authorization')


@pytest.mark.usefixtures('ldap_nosync', 'cleanup_users')
def test_1000_users_as_delegated_ou_admin(ou_admin_connection, ou):
    lo = ou_admin_connection(ou.admin_dn, ou.admin_password)
    durations = run_operations(lo, ou)
    check_durations(durations, ENGINE, f'authorization engine: {ENGINE}')
