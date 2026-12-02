#!/usr/share/ucs-test/runner bash
# shellcheck shell=bash
## desc: Start Samba via the Univention control unit
## exposure: careful
## roles: [domaincontroller_master, domaincontroller_backup, domaincontroller_slave]
## packages: [univention-samba4]
## tags: [samba-systemd]

set -eu

. "$TESTLIBPATH/base.sh" || exit 137

control_unit=univention-samba.service
addc_unit=samba-ad-dc.service
bgqd_unit=samba-bgqd.service
smbd_unit=smbd.service
winbind_unit=winbind.service

# Setup
control_unit_state=$(systemctl is-active "$control_unit") ||:
bgqd_state=$(systemctl is-active "$bgqd_unit") ||:
teardown() {
    if [ "$control_unit_state" != "active" ] ; then
        systemctl stop "$control_unit"
    fi
    if [ "$bgqd_state" != "active" ] ; then
        systemctl stop "$bgqd_unit"
    fi
}
trap teardown INT TERM EXIT

systemctl stop "$bgqd_unit"
systemctl stop "$control_unit"

! systemctl is-active --quiet "$addc_unit" || fail_fast 1 "Expected $addc_unit to be inactive."
! pgrep smbd >/dev/null || fail_fast 1 "Expected no smbd processes."
! pgrep nmbd >/dev/null || fail_fast 1 "Expected no nmbd processes."
! pgrep bgqd >/dev/null || fail_fast 1 "Expected no bgqd processes."

# Test
systemctl start "$control_unit"
systemctl is-active --quiet "$control_unit" || fail_fast 10 "Expected $control_unit to start."
systemctl is-active --quiet "$addc_unit" || fail_fast 10 "Expected $addc_unit to start with $control_unit."
! systemctl is-active --quiet "$bgqd_unit" || fail_fast 10 "Expected $bgqd_unit to not start with $control_unit."
! systemctl is-active --quiet "$smbd_unit" || fail_fast 10 "Expected $smbd_unit to not start with $control_unit."
! systemctl is-active --quiet "$winbind_unit" || fail_fast 10 "Expected $winbind_unit to not start with $control_unit."
pgrep smbd >/dev/null || fail_fast 10 "Expected smbd to start as part of Samba."

exit "$RETVAL"
