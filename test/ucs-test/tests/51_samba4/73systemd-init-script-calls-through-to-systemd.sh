#!/usr/share/ucs-test/runner bash
# shellcheck shell=bash
## desc: The /etc/init.d/samba init script should work for compatibility.
## exposure: careful
## roles: [domaincontroller_master, domaincontroller_backup, domaincontroller_slave]
## packages: [univention-samba4]
## tags: [samba-systemd]

set -eu

. "$TESTLIBPATH/base.sh" || exit 137

control_unit=univention-samba.service
addc_unit=samba-ad-dc.service
bgqd_unit=samba-bgqd.service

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

# Test
/etc/init.d/samba start  >/dev/null
systemctl is-active --quiet "$addc_unit" || fail_fast 10 "Expected $addc_unit to start."

addc_before="$(systemctl show --property=InvocationID --value "$addc_unit")"
[[ -n "$addc_before" ]] || fail "No InvocationID for $addc_unit before restart."

/etc/init.d/samba restart >/dev/null
systemctl is-active --quiet "$addc_unit" || fail_fast 10 "Expected $addc_unit to restart."
addc_after="$(systemctl show --property=InvocationID --value "$addc_unit")"
[[ -n "$addc_after" && "$addc_after" != "$addc_before" ]] || \
    fail_fast 10 "Expected InvocationID of $addc_unit to change after restart."

/etc/init.d/samba stop >/dev/null
! systemctl is-active --quiet "$addc_unit" || fail_fast 10 "Expected $addc_unit to stop."

exit "$RETVAL"
