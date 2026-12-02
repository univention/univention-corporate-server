control_unit=univention-samba.service
addc_unit=samba-ad-dc.service
bgqd_unit=samba-bgqd.service
smbd_unit=smbd.service
winbind_unit=winbind.service

control_unit_state=$(systemctl is-active "$control_unit") || true
bgqd_state=$(systemctl is-active "$bgqd_unit") || true

systemd_teardown() {
    if [ "$control_unit_state" != "active" ] ; then
        systemctl stop "$control_unit"
    else
        systemctl stop "$control_unit"
    fi
    if [ "$bgqd_state" != "active" ] ; then
        systemctl stop "$bgqd_unit"
    else
        systemctl stop "$bgqd_unit"
    fi
}
trap systemd_teardown INT TERM EXIT
