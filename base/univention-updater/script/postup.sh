#!/bin/bash
# SPDX-FileCopyrightText: 2010-2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

# shellcheck disable=SC2317

export DEBIAN_FRONTEND=noninteractive

UPDATER_LOG="/var/log/univention/updater.log"
exec 3>>"$UPDATER_LOG"
UPDATE_NEXT_VERSION="$1"

have () {
	command -v "$1" >/dev/null 2>&1
}
die () {
	echo "$*" >&2
	exit 1
}
apt_install () {
	DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Options::=--force-confold -o DPkg::Options::=--force-overwrite -o DPkg::Options::=--force-overwrite-dir -y --allow-unauthenticated --allow-downgrades --allow-remove-essential --allow-change-held-packages install "$@" >&3 2>&3
}
apt_reinstall () {
	apt_install --reinstall "$@"
}
check_and_install () {
	is_installed "$1" &&
		apt_install "$1"
}
check_and_reinstall () {
	is_installed "$1" &&
		reinstall "$1"
}
is_installed () {
	[ 'install' = "$(dpkg-query -f '${db:Status-Want}' -W "$1")" ]
}
is_deinstalled () {
	[ 'deinstall' = "$(dpkg-query -f '${db:Status-Want}' -W "$1")" ]
}
is_joined () {
	[ -f /var/univention-join/joined ]
}

echo -n "Running postup.sh script:"
echo >&3
date >&3 2>&3

eval "$(univention-config-registry shell)" >&3 2>&3
# shellcheck source=/dev/null
. /usr/share/univention-lib/ucr.sh || exit $?

case "${server_role:-}" in
domaincontroller_master) apt_install univention-server-master ;;
domaincontroller_backup) apt_install univention-server-backup ;;
domaincontroller_slave) apt_install univention-server-slave ;;
memberserver) apt_install univention-server-member ;;
'') ;;  # unconfigured
*) die "The server role '$server_role' is not supported!" ;;
esac

if [ -f /etc/timezone ]; then
	timezone="$(< /etc/timezone)"
	if [ ! -L /etc/localtime ] && [ -e "/usr/share/zoneinfo/$timezone" ]; then
		rm -f /etc/localtime
		ln -s "/usr/share/zoneinfo/$timezone" /etc/localtime
	fi
	rm -f /etc/timezone
fi

if [ "$server_role" = domaincontroller_master ] && have univention-self-service-migrate-passwordreset-db; then
	if ! univention-self-service-migrate-passwordreset-db >&3 2>&3; then
		echo "Warning: Could not migrate password reset token timestamps; legacy timestamps will be treated as UTC." >&3
	fi

fi

is_ucr_true update53/skip/autoremove ||
	DEBIAN_FRONTEND=noninteractive apt-get -y --allow-unauthenticated --allow-downgrades --allow-remove-essential --allow-change-held-packages autoremove >&3 2>&3

# removes temporary sources list (always required)
rm -f /etc/apt/sources.list.d/00_ucs_temporary_installation.list /etc/apt/sources.list.d/00_ucs_temporary_installation.sources

# Bug #59408: move the entries of /etc/apt/sources.list to a file in the DEB822 format
is_ucr_true update53/skip/sources-migration ||
	python3 -c 'import sys; from univention.updater.sources import main; sys.exit(main(sys.argv[1:]))' --migrate --backup /etc/apt/sources.list.upgrade530.bak >&3 2>&3
for sources_list in /etc/apt/sources.list.d/*.list; do
	[ -e "$sources_list" ] || continue
	echo "Note: $sources_list uses the deprecated one-line format. It can be converted with 'apt modernize-sources'." >&3
done

# removing the atd service conf file that is setting the KillMode attribute
if [ -e "/etc/systemd/system/atd.service.d/update530.conf" ]; then
	rm -f /etc/systemd/system/atd.service.d/update530.conf
	rmdir --ignore-fail-on-non-empty /etc/systemd/system/atd.service.d/
	systemctl daemon-reload
fi

# executes custom postup script (always required)
if [ -n "${update_custom_postup:-}" ]; then
	if [ -f "$update_custom_postup" ]; then
		if [ -x "$update_custom_postup" ]; then
			echo -n "Running custom postupdate script $update_custom_postup"
			"$update_custom_postup" "$UPDATE_NEXT_VERSION" >&3 2>&3
			echo "Custom postupdate script $update_custom_postup exited with exitcode: $?" >&3
		else
			echo "Custom postupdate script $update_custom_postup is not executable" >&3
		fi
	else
		echo "Custom postupdate script $update_custom_postup not found" >&3
	fi
fi

have univention-check-templates &&
	! univention-check-templates >&3 2>&3 &&
	echo "Warning: UCR templates were not updated. Please check $UPDATER_LOG or execute univention-check-templates as root."

is_joined &&
	udm "computers/$server_role" modify \
		--binddn "${ldap_hostdn:?}" \
		--bindpwdfile "/etc/machine.secret" \
		--dn "${ldap_hostdn:?}" \
		--set operatingSystem="Univention Corporate Server" \
		--set operatingSystemVersion="$UPDATE_NEXT_VERSION" >&3 2>&3

# Bug #60198: memberOf was optional before UCS 5.2-0, existing entries were never updated
if [ "$UPDATE_NEXT_VERSION" != "5.2-8" ]; then
	:
elif is_ucr_true update52/skip/update_memberof; then
	echo "Skipping the memberOf update as requested by update52/skip/update_memberof" >&3
elif is_joined && [ -x /usr/share/univention-ldap-overlay-memberof/univention-update-memberof ]; then
	echo "Updating missing memberOf values" >&3
	/usr/share/univention-ldap-overlay-memberof/univention-update-memberof >&3 2>&3 ||
		echo "Warning: univention-update-memberof failed. Please check $UPDATER_LOG."
fi

# Bug #44188: recreate and reload packetfilter rules to make sure the system is accessible
service univention-firewall restart >&3 2>&3

# run remaining joinscripts
case "${server_role:-}" in
domaincontroller_master) univention-run-join-scripts >&3 2>&3 ;;
esac

# Bug #52971: fix __pycache__ directory permissions
find /usr/lib/python3/dist-packages/ -type d -not -perm 755 -name __pycache__ -exec chmod 755 {} +

# Bug #59959: remove libpam-univentionmailcyrus
if is_installed libpam-univentionmailcyrus 2>/dev/null; then
	if grep -rqsE '^[^#]*pam_univentionmailcyrus' /etc/pam.d/; then
		echo "libpam-univentionmailcyrus kept: still used in /etc/pam.d" >&3
	elif ! dpkg --no-act --purge libpam-univentionmailcyrus >/dev/null 2>&1; then
		echo "libpam-univentionmailcyrus kept: other packages depend on it" >&3
	else
		dpkg --purge libpam-univentionmailcyrus >&3 2>&3
	fi
fi

# Bug #52923 #57296: switch back to old fetchmail/autostart status
if [ -n "$(ucr search "^fetchmail/autostart/update530$")" ] ; then
	eval "$(ucr shell fetchmail/autostart/update530)"
	if [ -z "$fetchmail_autostart_update530" ] ; then
		ucr unset fetchmail/autostart >&3 2>&3
	else
		ucr set fetchmail/autostart="$fetchmail_autostart_update530" >&3 2>&3
	fi
	ucr unset fetchmail/autostart/update530 >&3 2>&3
	echo "Please note:" >&3
	echo "The following fetchmail restart might fail if fetchmail is unconfigured." >&3
	echo "This is usually no error." >&3
	systemctl restart fetchmail >&3 2>&3
fi

# remove backup packages sources
rm -f /etc/apt/sources.list.d/{15_ucs-online-version,20_ucs-online-component}.{list,sources}.upgrade530.bak

echo "


****************************************************
*    THE UPDATE HAS BEEN FINISHED SUCCESSFULLY.    *
* Please make a page reload of UMC and login again *
****************************************************


" >&3 2>&3

echo "done."
date >&3

# make sure that UMC server is restarted (Bug #43520, Bug #33426)
at now >&3 2>&3 <<EOF
sleep 30
exec >>"$UPDATER_LOG" 2>&1

# Bug #47436: Only re-enable Apache2 and UMC if USS is not running. USS will re-enable Apache2 and UMC.
/usr/share/univention-updater/enable-apache2-umc \$(pgrep -f /usr/lib/univention-system-setup/scripts/setup-join.sh >/dev/null && echo '--no-restart')

# Bug #48808
univention-app update || true
univention-app register --app || true

# Bug #53212 (4.4-x to 5.0-0)
if dpkg -l univention-samba4 | grep -q ^ii; then
	if samba-tool drs showrepl 2>&1 | egrep -q "DsReplicaGetInfo (.*) failed"; then
		systemctl restart samba.service || true
	fi
	sleep 5
	if [ "\$(pgrep -c '(samba|rpc[([]|s3fs|cldap|ldap|drepl|kdc|kcc|ntp_signd|dnsupdate|winbindd|wrepl)')" -lt 10 ]; then  # should be about 25
		echo 'WARNING '
		echo 'WARNING: There are too few samba processes running. Please check functionality before updating other UCS systems!'
		echo 'WARNING '
	fi
	if ! univention-s4search -s base -b '' defaultNamingContext >/dev/null 2>&1; then
		echo 'ERROR '
		echo 'ERROR: Samba/AD LDAP is not available. Please check functionality before updating other UCS systems!'
		echo 'ERROR '
	fi
fi

# kill UMCP based univention-management-console-server
pgrep -f /usr/sbin/univention-management-console-server | while read pid; do
	lsof -iTCP:"6670" -sTCP:LISTEN -nP | awk '{ print $2}' | grep -q "^${pid}$" && kill "$pid"
done
pkill -f '/usr/bin/python3.*/usr/sbin/univention-management-console-web-server'
EOF

exit 0
