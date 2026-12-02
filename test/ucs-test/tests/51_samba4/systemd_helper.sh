addc_unit=samba.service
bgqd_unit=samba-bgqd.service
smbd_unit=smbd.service
winbind_unit=winbind.service

addc_state=$(systemctl is-active "$addc_unit") || true
bgqd_state=$(systemctl is-active "$bgqd_unit") || true

autostart=$(ucr get samba4/autostart)
ucr set samba4/autostart=yes >/dev/null

systemd_teardown() {
    if [ "$addc_state" != "active" ] ; then
        systemctl stop "$addc_unit"
    else
        systemctl start "$addc_unit"
    fi
    if [ "$bgqd_state" != "active" ] ; then
        systemctl stop "$bgqd_unit"
    else
        systemctl start "$bgqd_unit"
    fi
    # Reset restart counters for following tests.
    systemctl reset-failed
    ucr set samba4/autostart=$autostart >/dev/null
}
trap systemd_teardown INT TERM EXIT

# Retry a command until it exits 0.
wait_until() {
    local i ret=0 negate=0 full_command="$@"
    if [[ ${1-} == '!' ]]; then
        negate=1
        shift
    fi

    for i in {1..50} ; do
        if (( negate )); then
            ! "$@" ; ret=$?
        else
            "$@" ; ret=$?
        fi
        [ $ret = 0 ] && return 0
        sleep 0.1
    done
    echo "Still unsuccessful after waiting: $full_command"
    return $ret
}
