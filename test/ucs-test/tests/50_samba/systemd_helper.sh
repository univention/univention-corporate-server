smbd_unit=samba.service
bgqd_unit=samba-bgqd.service
winbind_unit=winbind.service
nmbd_unit=nmbd.service

smbd_unit_state=$(systemctl is-active "$smbd_unit") || true
bgqd_state=$(systemctl is-active "$bgqd_unit") || true
winbind_state=$(systemctl is-active "$winbind_unit") || true
nmbd_state=$(systemctl is-active "$nmbd_unit") || true

autostart=$(ucr get samba/autostart)
ucr set samba/autostart=yes >/dev/null

systemd_teardown() {
    if [ "$smbd_unit_state" != "active" ] ; then
        systemctl stop "$smbd_unit"
    else
        systemctl start "$smbd_unit"
    fi
    if [ "$bgqd_state" != "active" ] ; then
        systemctl stop "$bgqd_unit"
    else
        systemctl start "$bgqd_unit"
    fi
    if [ "$winbind_state" != "active" ] ; then
        systemctl stop "$winbind_unit"
    else
        systemctl start "$winbind_unit"
    fi
    if [ "$nmbd_state" != "active" ] ; then
        systemctl stop "$nmbd_unit"
    else
        systemctl start "$nmbd_unit"
    fi
    # Reset restart counters for following tests.
    systemctl reset-failed
    ucr set samba/autostart=$autostart >/dev/null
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
