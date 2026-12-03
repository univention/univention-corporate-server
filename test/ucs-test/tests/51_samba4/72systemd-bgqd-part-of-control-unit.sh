#!/usr/share/ucs-test/runner bash
# shellcheck shell=bash
## desc: |
##    samba-bgqd.service should be handled by the control unit if started.
##    Restarting and stopping Samba should also restart samba-bgqd if it was
##    running (i.e. started manually).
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

systemctl start "$control_unit"
systemctl start "$bgqd_unit"

systemctl is-active --quiet "$bgqd_unit" || fail_fast 1 "Expected $bgqd_unit to be active."
bgqd_before="$(systemctl show --property=InvocationID --value "$bgqd_unit")"
[[ -n "$bgqd_before" ]] || fail "No InvocationID for $bgqd_unit before restart."

# Test
systemctl restart "$control_unit"
systemctl is-active --quiet "$bgqd_unit" || fail_fast 10 "Expected $bgqd_unit to restart with $control_unit."

bgqd_after="$(systemctl show --property=InvocationID --value "$bgqd_unit")"
[[ -n "$bgqd_after" && "$bgqd_after" != "$bgqd_before" ]] || \
    fail_fast 10 "Expected InvocationID of $bgqd_unit to change after restart."

systemctl stop "$control_unit"
! systemctl is-active --quiet "$bgqd_unit" || fail_fast 10 "Expected $bgqd_unit to stop with $control_unit."

exit "$RETVAL"
