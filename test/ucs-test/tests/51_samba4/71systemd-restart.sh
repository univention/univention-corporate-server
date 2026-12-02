#!/usr/share/ucs-test/runner bash
# shellcheck shell=bash
## desc: Restart Samba via the Univention control unit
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
systemctl start "$control_unit"

systemctl is-active --quiet "$addc_unit" || fail_fast 1 "Expected $addc_unit to be active."
pgrep smbd >/dev/null || fail_fast 1 "Expected an smbd process."
control_before="$(systemctl show --property=InvocationID --value "$control_unit")"
addcbefore="$(systemctl show --property=InvocationID --value "$addc_unit")"
[[ -n "$control_before" ]] || fail "No InvocationID for $control_unit before restart."
[[ -n "$addcbefore" ]] || fail "No InvocationID for $addc_unit before restart."

# Test
systemctl restart "$control_unit"
systemctl is-active --quiet "$control_unit" || fail_fast 10 "Expected $control_unit to restart."
systemctl is-active --quiet "$addc_unit" || fail_fast 10 "Expected $addc_unit to restart with $control_unit."
pgrep smbd >/dev/null || fail_fast 10 "Expected an smbd process."
! systemctl is-active --quiet "$bgqd_unit" || fail_fast 10 "Expected $bgqd_unit to not start with $control_unit."
! systemctl is-active --quiet "$smbd_unit" || fail_fast 10 "Expected $smbd_unit to not start with $control_unit."
! systemctl is-active --quiet "$winbind_unit" || fail_fast 10 "Expected $winbind_unit to not start with $control_unit."

control_after="$(systemctl show --property=InvocationID --value "$control_unit")"
addcafter="$(systemctl show --property=InvocationID --value "$addc_unit")"
[[ -n "$control_after" && "$control_after" != "$control_before" ]] || \
    fail_fast 10 "Expected InvocationID of $control_unit to change after restart."
[[ -n "$addcafter" && "$addcafter" != "$addcbefore" ]] || \
    fail_fast 10 "Expected InvocationID of $addc_unit to change after restart."

exit "$RETVAL"
