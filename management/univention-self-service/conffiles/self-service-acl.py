#
# self-servic-acl
#  config registry module to update self-service ACLs
#
# SPDX-FileCopyrightText: 2019-2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

import os
import subprocess
from datetime import UTC, datetime


ACL_TEMPLATE = '''
access to filter="univentionObjectType=users/user" attrs=%(ldap_attributes)s
    by self write
    by * +0 break

'''

ACL_FILE_PATH = os.path.join('/usr/share/univention-self-service/', '64selfservice_userattributes.acl')
PROFILEDATA_ENABLED = 'umc/self-service/profiledata/enabled'
LDAP_ATTRIBUTES = 'self-service/ldap_attributes'


def handler(configRegistry, changes):
    backend_server = configRegistry.get('self-service/backend-server', configRegistry.get('ldap/master'))
    if '%(hostname)s.%(domainname)s' % configRegistry != backend_server:
        print('self-service-acl module only runs on the self-service backend server %s' % (backend_server,))
        return
    if configRegistry.get('server/role') not in ('domaincontroller_master', 'domaincontroller_backup'):
        print('self-service-acl module can only run on role Primary or Backup Directory Node')
        return

    params = {}
    params['ldap_attributes'] = configRegistry.get(LDAP_ATTRIBUTES, None)
    profiledata_enabled = configRegistry.is_true(PROFILEDATA_ENABLED, False)

    # Frontends write profile data through this ACL, so unregister it only when this change disables it on the backend.
    # A package upgrade (`ucr register` passes None as every old value) or moving the backend to this host keeps the ACL.
    old_profiledata_enabled = changes[PROFILEDATA_ENABLED][0] if PROFILEDATA_ENABLED in changes else configRegistry.get(PROFILEDATA_ENABLED)
    old_ldap_attributes = changes[LDAP_ATTRIBUTES][0] if LDAP_ATTRIBUTES in changes else configRegistry.get(LDAP_ATTRIBUTES)
    acl_was_enabled = configRegistry.is_true(value=old_profiledata_enabled or '') and bool(old_ldap_attributes)

    # increment version with each change
    version_by_date = datetime.now(UTC).strftime('%Y%m%d%H%M%S')

    if profiledata_enabled and params['ldap_attributes']:
        # remove whitespace (split at ',', map str.strip to list, join list with ','
        params['ldap_attributes'] = ','.join(x.strip() for x in params['ldap_attributes'].split(','))

        with open(ACL_FILE_PATH, 'w') as acl_file:
            try:
                acl_file.write(ACL_TEMPLATE % params)
                acl_file.flush()
            except OSError as exc:
                print('Error writing updated LDAP ACL!\n %s' % exc)
                return
        try:
            cmd = ["/usr/sbin/univention-self-service-register-acl", "register", "%s" % ACL_FILE_PATH, "%s" % version_by_date]
            print('Registering ACL in LDAP')
            subprocess.call(cmd, shell=False)
        except subprocess.CalledProcessError as e:
            print('Error registering updated LDAP ACL!\n %s' % e.output)

    elif acl_was_enabled:
        try:
            cmd = ["/usr/sbin/univention-self-service-register-acl", "unregister", "%s" % ACL_FILE_PATH, "%s" % version_by_date]
            subprocess.call(cmd, shell=False)
        except subprocess.CalledProcessError as e:
            print('Error unregistering updated LDAP ACL!\n %s' % e.output)

    else:
        print('Not unregistering the self-service ACL, because this change did not disable %s or empty %s.' % (PROFILEDATA_ENABLED, LDAP_ATTRIBUTES))
