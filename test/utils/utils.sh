#!/bin/bash
# SPDX-FileCopyrightText: 2013-2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

# shellcheck disable=SC2015,SC2317

set -x

die () {
	echo "${0##*/}: $*" >&2
	exit 1
}

have () {
	command -v "${1:?command}" >/dev/null 2>&1
}

FTP_DOM='software-univention.de' FTP_SCHEME='https' FTP_TEST_REPO="updates-test"
PROVISIONING_SERVICE_APP='provisioning-service=0.0.0-MR-24301-univention/dev/projects/provisioning!459'

# systemd-detect-virt is no longer reliable, it returns kvm in ec2 in some
# cases (don't know why yet), so we check the system-uuid first, see
# https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/identify_ec2_instances.html
if [[ ! "$(dmidecode --string system-uuid)" =~ ^ec2.* ]]; then
	case "${VIRTTECH:=$(systemd-detect-virt)}" in
	amazon|xen) ;;
	qemu|kvm) FTP_DOM='knut.univention.de' FTP_SCHEME='http' FTP_TEST_REPO="updates-test" ;;
	esac
fi

basic_setup_allow_uss () {
	# force dpkg not to call "sync" during package installations/updates
	echo force-unsafe-io > /etc/dpkg/dpkg.cfg.d/force-unsafe-io
	case "$VIRTTECH" in
	qemu|kvm)
		echo "KVM detected"
		ucr set --force dhclient/linklocal/fallback=false dhclient/options/timeout=30
		;;
	amazon|xen)
		echo "Assuming Amazon Cloud"
		;;
	esac

	_fix_grub56574
	_fix_dns46993
	_disable_apt

	ucr set --force updater/identify="UCS (EC2 Test)"

	sa_bug53751
}

_fix_grub56574 () {  # Bug #38911,56574: Fix GRUB root device
	local bdev
	bdev="$(/usr/sbin/grub-probe -t disk /boot/grub)" &&
		[ -n "$bdev" ] &&
		echo set grub-pc/install_devices "$bdev" | DEBIAN_FRONTEND=noninteractive debconf-communicate
}

_fix_dns46993 () {  # Bug #46993: Use AmazonProvidedDNS/dnsmasq4kvm and remove OpenDNS resolver
	[ -f /var/univention-join/joined ] &&
		return 0
	declare -a v=()
	read -a v -r < <(
		sed -rne 's/^nameserver\s+([.0-9]+|[.0-9:A-Fa-f]+)\s*$/\1/;T;/^208\.67\.22[02]\.22[02]|^2620:0+:0?cc[cd]::0*2$/d;p' /etc/resolv.conf |
		head -n 3 |
		cat -n |
		sed -re 's,^\s*([0-9]+)\s+(.+),nameserver\1=\2 dns/forwarder\1=\2,'
	)
	ucr unset {nameserver,dns/forwarder}{1,2,3}
	ucr set nameserver/external=false "${v[@]}"
}

_disable_apt () {
	ucr set update/check/cron/enabled=false update/check/boot/enabled=false mail/antispam/rules/autoupdate?yes server/password/cron='#0 1 * * *'
	systemctl reload cron.service || true

	# Disable apt-daily.service running /usr/lib/apt/apt.systemd.daily
	echo 'APT::Periodic::Enable 0;' >/etc/apt/apt.conf.d/90no-apt-daily.conf
	[ -f /var/lib/apt/lists/lock ] || return 0
	python3 -c 'import fcntl;lock=open("/var/lib/apt/lists/lock","r+");fcntl.lockf(lock.fileno(),fcntl.LOCK_EX)'
}

basic_setup () {
	# dhcp may have renamed the transient hostname to the section name,
	# while ucr, /etc/hosts and dns keep the real one (Bug #59418)
	[ "$(hostname)" = "$(ucr get hostname)" ] || hostnamectl set-hostname "$(ucr get hostname)"

	basic_setup_allow_uss
	stop_uss_and_restore_profile

	# ssh setting to mitigate ssh connection failures during test runs
	ucr set sshd/ClientAliveCountMax=10
	service sshd restart

	# set strict mode for UDM so that the tests detect broken occurrences
	# but customers / PS scripts aren't affected immediately
	ucr set 'directory/manager/type-checking/strict=true'

	install_certum_trusted_root_ca
}

install_certum_trusted_root_ca () {
	[ -f /usr/share/ca-certificates/mozilla/Certum_Trusted_Root_CA.crt ] && return 0
	local CRT='/usr/local/share/ca-certificates/Certum_Trusted_Root_CA.crt'
	[ -f "$CRT" ] && return 0
	cat >"$CRT" <<'__CRT__'
-----BEGIN CERTIFICATE-----
MIIFwDCCA6igAwIBAgIQHr9ZULjJgDdMBvfrVU+17TANBgkqhkiG9w0BAQ0FADB6
MQswCQYDVQQGEwJQTDEhMB8GA1UEChMYQXNzZWNvIERhdGEgU3lzdGVtcyBTLkEu
MScwJQYDVQQLEx5DZXJ0dW0gQ2VydGlmaWNhdGlvbiBBdXRob3JpdHkxHzAdBgNV
BAMTFkNlcnR1bSBUcnVzdGVkIFJvb3QgQ0EwHhcNMTgwMzE2MTIxMDEzWhcNNDMw
MzE2MTIxMDEzWjB6MQswCQYDVQQGEwJQTDEhMB8GA1UEChMYQXNzZWNvIERhdGEg
U3lzdGVtcyBTLkEuMScwJQYDVQQLEx5DZXJ0dW0gQ2VydGlmaWNhdGlvbiBBdXRo
b3JpdHkxHzAdBgNVBAMTFkNlcnR1bSBUcnVzdGVkIFJvb3QgQ0EwggIiMA0GCSqG
SIb3DQEBAQUAA4ICDwAwggIKAoICAQDRLY67tzbqbTeRn06TpwXkKQMlzhyC93yZ
n0EGze2jusDbCSzBfN8pfktlL5On1AFrAygYo9idBcEq2EXxkd7fO9CAAozPOA/q
p1x4EaTByIVcJdPTsuclzxFUl6s1wB52HO8AU5853BSlLCIls3Jy/I2z5T4IHhQq
NwuIPMqw9MjCoa68wb4pZ1Xi/K1ZXP69VyywkI3C7Te2fJmItdUDmj0VDT06qKhF
8JVOJVkdzZhpu9PMMsmN74H+rX2Ju7pgE8pllWeg8xn2A1bUatMn4qGtg/BKEiJ3
HAVz4hlxQsDsdUaakFjgao4rpUYwBI4Zshfjvqm6f1bxJAPXsiEodg42MEx51UGa
mqi4NboMOvJEGyCI98Ul1z3G4z5D3Yf+xOr1Uz5MZf87Sst4WmsXXw3Hw09Omiqi
7VdNIuJGmj8PkTQkfVXjjJU30xrwCSss0smNtA0Aq2cpKNgB9RkEth2+dv5yXMSF
ytKAQd8FqKPVhJBPC/PgP5sZ0jeJP/J7UhyM9uH3PAeXjA6iWYEMspA90+NZRu0P
qafegGtaqge2Gcu8V/OXIXoMsSt0Puvap2ctTMSYnjYJdmZm/Bo/6khUHL4wvYBQ
v3y1zgD2DGHZ5yQD4OMBgQ692IU0iL2yNqh7XAjlRICMb/gv1SHKHRzQ+8S1h9E6
Tsd2tTVItQIDAQABo0IwQDAPBgNVHRMBAf8EBTADAQH/MB0GA1UdDgQWBBSM+xx1
vALTn04uSNn5YFSqxLNP+jAOBgNVHQ8BAf8EBAMCAQYwDQYJKoZIhvcNAQENBQAD
ggIBAEii1QALLtA/vBzVtVRJHlpr9OTy4EA34MwUe7nJ+jW1dReTagVphZzNTxl4
WxmB82M+w85bj/UvXgF2Ez8sALnNllI5SW0ETsXpD4YN4fqzX4IS8TrOZgYkNCvo
zMrnadyHncI013nR03e4qllY/p0m+jiGPp2Kh2RX5Rc64vmNueMzeMGQ2Ljdt4NR
5MTMI9UGfOZR0800McD2RrsLrfw9EAUqO0qRJe6M1ISHgCq8CYyqOhNf6DR5UMEQ
GfnTKB7U0VEwKbOukGfWHwpjscWpxkIxYxeU72nLL/qMFH3EQxiJ2fAyQOaA4kZf
5ePBAFmo+eggvIksDkc0C+pXwlM2/KfUrzHN/gLldfq5Jwn58/U7yn2fqSLLiMmq
0Uc9NneoWWRrJ8/vJ8HjJLWG965+Mk2weWjROeiQWMODvA8s1pfrzgzhIMfatz7D
P78v3DSk+yshzWePS/Tj6tQ/50+6uaWTRRxmHyH6ZF5v4HaUMst19W7l9o/HuKTM
qJZ9ZPskWkoDbGs4xugDQ5r3V7mzKWmTOPQD8rv7gmsHINFSH5pkAnuYZttcTVoP
0ISVoDwUQwbKytu4QTbaakRnh6+v40URFWkIsr4WOZckbxJF0WddCajJFdr60qZf
E2Efv4WstK2tBZQIgx51F9NxO5NQI1mg7TyRVJ12AMXDuDjb
-----END CERTIFICATE-----
__CRT__
	update-ca-certificates
}

stop_uss_and_restore_profile () {
	local SRV='univention-system-setup-boot.service' job
	if [ 'LoadState=loaded' = "$(systemctl --property LoadState show "$SRV")" ]
	then
		# prevent future
		systemctl mask "$SRV"
		# cancel pending
		job="$(systemctl --property Job show "$SRV")" &&
			[ -n "${job#Job=}" ] &&
			systemctl cancel "${job#Job=}" ||
			:
		# kill current
		systemctl kill "$SRV"
		systemctl reset-failed "$SRV"
	fi

	local USS_PROFILE='/var/cache/univention-system-setup/profile'
	[ -f "${USS_PROFILE}.bak" ] &&
		[ ! -e "${USS_PROFILE}" ] &&
		mv "${USS_PROFILE}.bak" "${USS_PROFILE}"
	:
}

rotate_logfiles () {
	have logrotate || return 0

	# Do not race the periodic rotation: logrotate.timer runs daily with
	# Persistent=true, so the rotation missed while the appliance image sat in
	# the image store is caught up after boot, smeared over a window
	# (AccuracySec=12h on UCS 5.0, RandomizedDelaySec=1h on UCS 5.2) - i.e.
	# possibly right while this forced run is active. Two concurrent instances
	# then fight over the same rotation targets and both fail with
	# "destination /var/log/syslog already exists". logrotate only locks its
	# state file since 3.16, so on UCS 5.0 (3.14) nothing stops them. The
	# timer is left stopped on purpose: a rotation in the middle of a test run
	# would only truncate the logs collected afterwards.
	systemctl stop logrotate.timer 2>/dev/null

	local i
	for i in $(seq 30)
	do
		pgrep -x logrotate >/dev/null || break
		echo "rotate_logfiles: waiting for a running logrotate to finish ($i)" >&2
		sleep 2
	done

	# --wait-for-state-lock exists since logrotate 3.16 (UCS 5.2), it closes
	# the remaining window against an instance started by something else
	local opts=()
	logrotate --help 2>&1 | grep -q -e '--wait-for-state-lock' &&
		opts+=('--wait-for-state-lock')

	# Rotating is only housekeeping to keep the logs of this test run small,
	# never fail the whole test because of it.
	logrotate -f "${opts[@]}" /etc/logrotate.conf ||
		echo "WARNING: rotate_logfiles: logrotate failed with $?, ignoring" >&2
	return 0
}

prepare_domain_for_ucs52_preup_checks() {
	postgres_update '11' '15'

	if [ -x /usr/share/univention-directory-manager-tools/udm-remap-country-from-st-to-c ]; then
		/usr/share/univention-directory-manager-tools/udm-remap-country-from-st-to-c || return $?
	fi

	univention-ldapsearch -LLL '(&(objectClass=univentionNagiosServiceClass)(!(univentionNagiosUseNRPE=1)))' 1.1 | sed -rne 's#^dn: ##p' | while read -r dn; do udm nagios/service remove --dn "$dn"; done
	univention-ldapsearch -LLL 'objectClass=univentionNagiosTimeperiodClass' 1.1 | sed -rne 's#^dn: ##p' | while read -r dn; do udm nagios/timeperiod remove --dn "$dn" || ldapdelete -D "cn=admin,$(ucr get ldap/base)" -y /etc/ldap.secret "$dn"; done

	univention-ldapsearch -LLL '(objectClass=univentionSAMLIdpConfig)' 1.1 | ldapsearch-decode64 | sed -rne 's#^dn: ##p' | while read -r dn; do udm saml/idpconfig remove --dn "$dn"; done
	univention-ldapsearch -LLL '(objectClass=univentionSAMLServiceProvider)' 1.1 | ldapsearch-decode64 | sed -rne 's#^dn: ##p' | while read -r dn; do udm saml/serviceprovider remove --dn "$dn"; done

}

prepare_domain_for_ucs53_preup_checks() {
	rabbitmq_reset_for_ucs53
	if [ "$(ucr get server/role)" = "domaincontroller_master" ]; then
		/usr/share/univention-ldap/univention-update-univention-object-identifier || true  # might not exists yet in update-from-4.2-4 scenario
	fi

	return  # enable in UCS 5.3-1
	postgres_update '15' '17'
}

jenkins_updates () {
	ucr set update43/checkfilesystems=no update44/checkfilesystems=no update50/checkfilesystems=no update50/ignore_legacy_objects=yes update50/ignore_old_packages=yes
	local version_version version_patchlevel version_erratalevel target rc=0
	target="$(echo "${JOB_NAME:-}"|sed -rne 's,.*/UCS-([0-9]+\.[0-9]+-[0-9]+)/.*,\1,p')"
	# Update UCS@school instances always to latest patchlevel version
	[ -z "$target" ] && target="$(echo "${JOB_NAME:-}"|sed -rne 's,^UCSschool-([0-9]+\.[0-9]+)/.*,\1-99,p')"

	[ -n "${TARGET_VERSION:-}" ] && target="$TARGET_VERSION"
	[ -n "${RELEASE_UPDATE:-}" ] && release_update="$RELEASE_UPDATE"
	[ -n "${ERRATA_UPDATE:-}" ] && errata_update="$ERRATA_UPDATE"

	eval "$(ucr shell '^version/(version|patchlevel|erratalevel)$')"
	echo "Starting from ${version_version}-${version_patchlevel}+${version_erratalevel} to ${target}..."
	echo "release_update=$release_update"

	case "${release_update:-}" in
	public) upgrade_to_latest --updateto "$target" || rc=$? ;;
	testing) upgrade_to_testing --updateto "$target" || rc=$? ;;
	none|"") ;;
	*) die "Unknown release_update='$release_update'" ;;
	esac

	eval "$(ucr shell '^version/(version|patchlevel|erratalevel)$')"
	echo "Continuing from ${version_version}-${version_patchlevel}+${version_erratalevel} to ${target}..."
	echo "errata_update=$errata_update"

	case "${errata_update:-}" in
	testing) upgrade_to_latest_test_errata || rc=$? ;;
	public) upgrade_to_latest_errata || rc=$? ;;
	none|"") ;;
	*) die "Unknown errata_update='$errata_update'" ;;
	esac

	eval "$(ucr shell '^version/(version|patchlevel|erratalevel)$')"
	echo "Finished at ${version_version}-${version_patchlevel}+${version_erratalevel}"

	if [ -e /etc/apt/sources.list.d/99_extra_scope.sources.disabled ]; then
		# We update to the gitlab repo here and not with the updater.
		# Why: If the package has the same version in the gitlab and ucs repo
		#      we get a nasty endless loop because apt-get thinks the package
		#      installed is the version from the ucs repo and always wants
		#      to downgrade to the gitlab repo version.
		mv /etc/apt/sources.list.d/99_extra_scope.sources.disabled /etc/apt/sources.list.d/99_extra_scope.sources
		apt-get update
		eval "$(ucr shell update/commands/distupgrade)"
		$update_commands_distupgrade
	fi
	return $rc
}

upgrade_to_latest_patchlevel () {
	local updateto
	updateto="$(ucr get version/version)-99"
	upgrade_to_latest --updateto "$updateto"
}

upgrade_to_latest_errata () {
	local current
	current="$(ucr get version/version)-$(ucr get version/patchlevel)"
	upgrade_to_latest --updateto "$current"
}

upgrade_to_latest_test_errata_if () {
	local errata_update="${1:-$ERRATA_UPDATE}"
	[ "$errata_update" != "testing" ] ||
		upgrade_to_latest_test_errata
}

upgrade_to_latest_test_errata () {
	local current prev=DUMMY rc=0
	while current="$(ucr get version/version)-$(ucr get version/patchlevel)" && [ "$current" != "$prev" ]
	do
		if [ -x /root/activate-errata-test-scope.sh ]
		then
			/root/activate-errata-test-scope.sh
		fi
		upgrade_to_latest --updateto "$current"
		rc=$?
		prev="$current"
	done
	return $rc
}

upgrade_to_testing () {
	ucr set update42/skip/updater/check=yes
	set_repository_to_testing
	upgrade_to_latest "$@"
}

set_repository_to_testing () {
	ucr set repository/online/server="${FTP_SCHEME}://${FTP_TEST_REPO}.${FTP_DOM}/"
	apt-get -qq update
}
fix_repository_schema () {  # Bug #55044 - to be removed when upgrading from 5.0-2+e528
	local key='repository/online/server' repo
	repo="$(ucr get "$key")"
	case "$repo" in
	*://*) return 0 ;;
	esac
	ucr set "${key}=${FTP_SCHEME}://${repo}/"
}

set_repository_if_testing () {  # "[ENV:RELEASE_UPDATE]"
	case "${1:?missing testing argument}" in
	testing) set_repository_to_testing ;;
	esac
}

upgrade_to_latest () {
	ucr set repository/online=true
	_upgrade_to_latest "$@"
}
_upgrade_to_latest () {
	declare -i remain=300 rv delay=30
	declare -a upgrade_opts=("--noninteractive" "--ignoreterm" "--ignoressh")
	while true
	do
		if [ "true" = "$DISABLE_APP_UPDATES" ]; then
			upgrade_opts+=("--disable-app-updates")
		elif [[ -n "$(ucr get tests/domainadmin/username)" && -n "$(ucr get tests/domainadmin/pwdfile)" ]]; then
			upgrade_opts+=("--username" "$(ucr get tests/domainadmin/username)" "--pwdfile" "$(ucr get tests/domainadmin/pwdfile)")
		fi
		univention-upgrade "${upgrade_opts[@]}" "$@"
		rv="$?"
		case "$rv" in
		0) return 0 ;;  # success
		5) delay=30 ;;  # /var/lock/univention-updater exists
		*) delay=$remain ;;  # all other errors
		esac
		echo "ERROR: univention-upgrade failed exitcode $rv"
		if [ $rv -ne 0 ]; then
			route -n
			iptables -L -n -v
			eval "$(ucr shell repository/online/server)"
			repository_online_server="${repository_online_server%%/*}"
			ping -4 -c 3 "${repository_online_server#*:\/\/}"
		fi
		ps faxwww
		ucr search --brief --non-empty update/check
		[ $remain -gt 0 ] || return "$rv"
		remain+=-$delay
		sleep "$delay"  # Workaround for Bug #31561
	done
}

# temp. patch to retry source.list commit and apt-get update after error
patch_setup_join () {
	# shellcheck disable=SC2016
	local script='{ set -x; nscd -i hosts; grep -H . /etc/resolv.conf /etc/apt/sources.list.d/15_ucs-online-version.*; ifconfig; ping -c 4 "$(ucr get repository/online/server)"; nslookup "$(ucr get repository/online/server)"; sleep 60; ucr commit /etc/apt/sources.list.d/*; apt-get update; } ; grep -H . /etc/apt/sources.list.d/15_ucs-online-version.*'
	sed -i "s~^apt-get update\$~& || $script~" /usr/lib/univention-system-setup/scripts/setup-join.sh
}
_fix_ssh47233 () { # Bug #47233: ssh connection stuck on reboot
	local G='/etc/pam.d/common-session' T='/etc/univention/templates/files/etc/pam.d/common-session.d/10univention-pam_common'
	grep -Fqs 'pam_systemd.so' "$G" && return 0
	grep -Fqs 'pam_systemd.so' "$T" ||
		echo "session optional        pam_systemd.so" >>"$T"
	ucr commit "$G"
}

keycloak_migration() {
	# migration to keycloak before 5.2 update
	local rv
	domainname="$(ucr get domainname)"
	if [ "$(ucr get server/role)" = "domaincontroller_master" ]; then
		# Install keycloak
		rm /var/cache/univention-appcenter/$(ucr get repository/app_center/server)/$(ucr get version/version)/.etags
		univention-app update
		# shellcheck source=/dev/null
		. utils-keycloak.sh && install_upgrade_keycloak --set ucs/self/registration/check_email_verification="True"
		rv=$?
		if [ $rv -ne 0 ]; then
			dpkg -l | grep  univention-postgresql | grep ^ii || apt-get -s -o Debug::pkgProblemResolver=yes install univention-postgresql
		fi
		configure_umc_keycloak
		# migration
		univention-keycloak-migration-status -f -d -c
	else
		configure_umc_keycloak
		# TODO do we need to run univention-keycloak-migration-status on other roles?
	fi
}

configure_umc_keycloak() {
	# shellcheck source=/dev/null
	. utils-keycloak.sh && keycloak_saml_idp_setup
	# shellcheck source=/dev/null
	. utils-keycloak.sh && keycloak_umc_oidc_idp_setup
	domainname="$(ucr get domainname)"
}

assert_apt_sources () {
	# a transient DNS or network error during a ucr commit leaves the sources.list
	# snippets without any deb entries
	local f attempt rv=0
	for f in /etc/apt/sources.list.d/{15_ucs-online-version,20_ucs-online-component}.{list,sources}
	do
		[ -e "$f" ] || continue
		for attempt in 1 2 3
		do
			grep -q '^# An error occurred during the repository check' "$f" || break
			echo "WARNING: repository check failed while rendering $f (attempt $attempt), retrying:"
			grep '^#' "$f" | tail -n 15
			sleep 10
			ucr commit "$f"
		done

		if grep -q '^# An error occurred during the repository check' "$f"
		then
			echo "ERROR: repository check failed while rendering $f, apt cannot install UCS packages:"
			cat "$f"
			rv=1
		fi
	done
	return $rv
}

run_setup_join () {
	local rv=0
	patch_setup_join # temp. remove me
	set -o pipefail
	/usr/lib/univention-system-setup/scripts/setup-join.sh ${1:+"$@"} | tee -a /var/log/univention/setup.log || rv=$?
	if [ $rv -ne 0 ]; then
		route -n
		iptables -L -n -v
		eval "$(ucr shell repository/online/server)"
		repository_online_server=$(printf '%s\n' "$repository_online_server" | sed -E 's#^[^:]+://([^/]+).*#\1#')
		ping -4 -c 3 "${repository_online_server#*:\/\/}"
	fi
	set +o pipefail
	assert_apt_sources || rv=$?
	ucr set apache2/startsite='univention/' # Bug #31682
	deb-systemd-invoke try-reload-or-restart univention-management-console-server apache2
	ucr unset --forced update/available
	# No this breaks univention-check-templates -> 00_checks.81_diagnostic_checks.test _fix_ssh47233  # temp. remove me

	# enable storage of coredumps so that 99_end/07_coredumps.py lists them
	[ "$IS_SETUP_JOB" != "true" ] && enable_core_dumps

	return $rv
}


run_setup_join_on_non_master () {
	local admin_password="${1:-univention}" nameserver1
	nameserver1="$(sed -ne 's|^nameserver=||p' /var/cache/univention-system-setup/profile)"
	if [ -n  "$nameserver1" ]; then
		ucr set nameserver1="$nameserver1"
	fi
	printf '%s' "$admin_password" >/tmp/univention
	run_setup_join --dcaccount Administrator --password_file /tmp/univention
}

wait_for_reboot () {
	local i=0 rv=0
	while [ $i -lt 900 ]
	do
		pidof apache2 && break
		sleep 1
		i=$((i + 1))
	done
	if [ $i = 900 ]; then
		echo "WARNING: wait_for_reboot: Did not find running apache after 900 seconds"
		rv=1
	fi
	# Wait a little bit more otherwise other services are not available
	sleep 30
	return $rv
}

wait_for_replication () {
	local timeout=${1:-3600}
	local steps=${2:-10}
	local timestamp
	timestamp=$(date +"%s")
	echo "Waiting for replication..."
	while ! /usr/lib/nagios/plugins/check_univention_replication; do
		if [ "$((timestamp+timeout))" -lt "$(date +"%s")" ]; then
			echo "ERROR: replication incomplete."
			return 1
		fi
		sleep "$steps"
	done
	return 0
}

wait_for_process () {
	local timeout=${1:-3600}
	local steps=${2:-10}
	local process_name=${3:?Missing process name}
	local timestamp
	timestamp=$(date +"%s")
	echo "Waiting for process '$process_name'..."
	while ! pgrep -f "$process_name" >/dev/null; do
		if [ "$((timestamp+timeout))" -lt "$(date +"%s")" ]; then
			echo "ERROR: process '$process_name' does not run."
			return 1
		fi
		sleep "$steps"
	done
	return 0
}

wait_for_dns () {
	local name=${1:?Missing name to resolve}
	local timeout=${2:-120}
	local steps=${3:-3}
	local timestamp
	timestamp=$(date +"%s")
	echo "Waiting for DNS to resolve '$name'..."
	while ! getent hosts "$name" >/dev/null 2>&1; do
		if [ "$((timestamp+timeout))" -lt "$(date +"%s")" ]; then
			echo "ERROR: DNS cannot resolve '$name' after ${timeout}s."
			return 1
		fi
		nscd -i hosts
		sleep "$steps"
	done
	return 0
}

wait_for_dns_value () {
	local name=${1:?Missing name to resolve}
	local expected=${2:?Missing expected IP}
	local timeout=${3:-120}
	local steps=${4:-3}
	local timestamp
	timestamp=$(date +"%s")
	echo "Waiting for DNS to resolve '$name' to '$expected'..."
	while [ "$(getent hosts "$name" | awk '{print $1; exit}')" != "$expected" ]; do
		if [ "$((timestamp+timeout))" -lt "$(date +"%s")" ]; then
			echo "ERROR: '$name' did not resolve to '$expected' after ${timeout}s (got: $(getent hosts "$name"))."
			return 1
		fi
		nscd -i hosts
		sleep "$steps"
	done
	return 0
}

# Check that a name resolves to exactly the given set of IP addresses. Needed
# for records with more than one address (e.g. ucs-sso-ng), where comparing a
# single address is not enough and the order is irrelevant, as bind rotates the
# addresses of such a record.
dns_resolves_to () {
	local name=${1:?Missing name to resolve}
	shift
	local expected=("${@:?Missing expected IPs}")
	[ "$(dig +short "$name" | sort | tr '\n' ' ')" = "$(printf '%s\n' "${expected[@]}" | sort | tr '\n' ' ')" ]
}

wait_for_slapd () {
	wait_for_process 600 1 /usr/sbin/slapd -f /etc/ldap/slapd.conf
}

wait_for_setup_process () {
	local i
	local SETUP_FILE="/var/www/ucs_setup_process_status.json"
	sleep 10
	for i in $(seq 1 1200); do
		[ -e "$SETUP_FILE" ] ||
			return 0
		sleep 3
	done
	echo "setup did not finish after 3600s, timeout"
	return 1
}

switch_app_center () {
	if [ "$UCS_TEST_APPCENTER" = "true" ]; then
		switch_to_test_app_center
	elif [ "$(ucr get repository/app_center/server)" != "appcenter.software-univention.de" ]; then
		univention-install --yes univention-appcenter-dev
		univention-app dev-use-test-appcenter --revert
	fi
}

switch_to_test_app_center () {
	local app rv=0
	have univention-app || return 1
	wait_for_dns appcenter-test.software-univention.de || return 1
	univention-install --yes univention-appcenter-dev
	univention-app dev-use-test-appcenter
	if [ -e /var/cache/appcenter-installed.txt ]; then
		for app in $(< /var/cache/appcenter-installed.txt)
		do
			if univention-app get "$app" DockerImage | grep -q ucs-appbox; then
				# update appbox at this point
				univention-app shell "$app" univention-upgrade --noninteractive --disable-app-updates
				univention-app shell "$app" univention-install -y univention-appcenter-dev || rv=$?
				univention-app shell "$app" univention-app dev-use-test-appcenter || rv=$?
			fi
			#if [ -n "$(univention-app get "$app" DockerImage)" ]; then
			#	univention-app shell "$app" univention-install -y univention-appcenter-dev || rv=$?
			#	univention-app shell "$app" univention-app dev-use-test-appcenter || rv=$?
			#fi
		done
	fi
	return $rv
}

switch_components_to_test_app_center () {
	ucr search --brief --value appcenter.software-univention.de |
		grep 'repository/online/component/.*/server' |
		awk -F ':' '{print $1}' |
		xargs -I % ucr set %="appcenter-test.software-univention.de/"
}

install_apps () {
	local app rv=0 username
	for app in "$@"; do echo "${app%%=*}" >>/var/cache/appcenter-installed.txt; done
	for app in "$@"
	do
		username="$(ucr get tests/domainadmin/account | sed -e 's/uid=//' -e 's/,.*//')"
		if [ -n "$(univention-app get "${app%%=*}" DockerImage)" ] || [ -n "$(univention-app get "${app%%=*}" DockerMainService)" ]; then
			if [ -z "$(ucr get "appcenter/apps/${app%%=*}/status")" ]; then
				univention-app install "$app" --noninteractive --username="$username" --pwdfile="$(ucr get tests/domainadmin/pwdfile)" || rv=$?
			elif univention-app info | grep --quiet --perl-regexp 'Upgradable: ?\S* '"$app"'(?: |$)\S*'; then
				univention-app upgrade "$app" --noninteractive --username="$username" --pwdfile="$(ucr get tests/domainadmin/pwdfile)" || rv=$?
			fi
		else
			univention-app install --noninteractive --username="$username" --pwdfile="$(ucr get tests/domainadmin/pwdfile)" "$app" || rv=$?
			univention-run-join-scripts -dcaccount "$username" -dcpwd "$(ucr get tests/domainadmin/pwdfile)"
		fi
	done
	return $rv
}

uninstall_apps () {
	local app rv=0 username
	for app in "$@"; do echo "$app" >>/var/cache/appcenter-uninstalled.txt; done
	for app in "$@"
	do
		if [ -n "$(univention-app get "$app" DockerImage)" ]; then
			username="$(ucr get tests/domainadmin/account | sed -e 's/uid=//' -e 's/,.*//')"
			univention-app remove "$app" --noninteractive --username="$username" --pwdfile="$(ucr get tests/domainadmin/pwdfile)" || rv=$?
		else
			/root/uninstall-app.py -a "$app" || rv=$?
		fi
	done
	return $rv
}

install_apps_master_packages () {
	local app rv=0 username
	for app in "$@"
	do
		[ -n "$(univention-app get "$app" DockerImage)" ] && continue
		univention-app install --noninteractive --only-master-packages "$app" || rv=$?
	done
	username="$(ucr get tests/domainadmin/account | sed -e 's/uid=//' -e 's/,.*//')"
	univention-app register --noninteractive --username="$username" --pwdfile="$(ucr get tests/domainadmin/pwdfile)"
	return $rv
}

install_with_unmaintained () {
	local rv=0
	wait_for_repo_server || rv=$?
	ucr set repository/online=true repository/online/unmaintained=yes
	# rebuild sources list on network error
	if grep -q "An error occurred during the repository check" /etc/apt/sources.list.d/15_ucs-online-version.*; then
		sleep 60
		ucr set repository/online=true repository/online/unmaintained=yes
	fi
	cat /etc/apt/sources.list.d/15_ucs-online-version.*
	univention-install --yes "$@" || rv=$?
	ucr set repository/online/unmaintained=no
	return $rv
}

install_docker_app_from_branch () {
	local app_name="${1:?}"
	local custom_docker_image="${2:-}"
	shift
	shift
	printf '%s' univention > /tmp/univention
	if [ -n "$custom_docker_image" ]; then
		univention-install --yes univention-appcenter-dev
    orig_image="$(univention-app get "$app_name" DockerImage|sed -n 's/^DockerImage: //p')"
    if [ -z "$orig_image" ]; then
      echo "ERROR: Could not determine original DockerImage for $app_name"
      return 1
    fi
    docker pull "$custom_docker_image"
    docker tag "$custom_docker_image" "$orig_image"
    univention-app dev-set "$app_name" "DockerImage=$custom_docker_image"
	fi
	declare -a cmd=(univention-app install "$app_name" --noninteractive --username Administrator --pwdfile /tmp/univention)
	"${cmd[@]}" ${1:+--set $@} || return $?
	container_name="appcenter/apps/$app_name/container"
	container="$(ucr get "$container_name")"
	commit="$(docker inspect --format='{{.Config.Labels.commit}}' "$container")"
	echo "Docker image built from commit: '$commit'"
}

wait_for_atd () {
	local timeout=${1:-600}
	local timestamp
	timestamp=$(date +"%s")
	echo "Waiting for atd queue to drain..."
	while atq 2>/dev/null | grep -q .; do
		if [ "$((timestamp+timeout))" -lt "$(date +"%s")" ]; then
			echo "WARNING: at jobs still queued after ${timeout}s, continuing."
			return 0
		fi
		sleep 5
	done
	return 0
}

wait_for_repo_server () {
	local i repository_online_server
	eval "$(ucr shell 'repository/online/server')"
	repository_online_server=${repository_online_server#https://}
	repository_online_server=${repository_online_server#http://}
	repository_online_server=${repository_online_server%%/*}
	for ((i=0; i<300; i++))
	do
		ping -c 2 "$repository_online_server" && return 0
		sleep 1
	done
	return 1
}

install_ucs_test () {
	wait_for_repo_server || return 1
	install_with_unmaintained ucs-test "$@"
}

install_ucs_test_from_errata_test () {
	wait_for_repo_server || return 1
	/root/activate-errata-test-scope.sh || return 1
	install_ucs_test "$@"
}

install_ucs_test_checks_from_errata_test () {
	local rv=0
	/root/activate-errata-test-scope.sh || rv=$?
	install_with_unmaintained ucs-test-checks "$@" || rv=$?
	return $rv
}

install_from_errata_test () {
	local rv=0
	/root/activate-errata-test-scope.sh || rv=$?
	install_with_unmaintained "$@" || rv=$?
	return $rv
}

install_additional_packages () {
	[ $# -ge 1 ] || return 0
	install_with_unmaintained "$@"
}

install_apps_test_packages () {
	local app rv=0
	ucr set repository/online/unmaintained=yes
	for app in "$@"
	do
		if [ -n "$(univention-app get "$app" DockerImage)" ]; then
			univention-app shell "$app" apt-get download "ucs-test-$app" &&
			dpkg -i "/var/lib/docker/overlay/$(ucr get "appcenter/apps/$app/container")/merged/ucs-test-${app}_"*.deb &&
			univention-install -f --yes || rv=$?
		else
			univention-install --yes "ucs-test-$app" || rv=$?
		fi
	done
	ucr set repository/online/unmaintained=no
	return $rv
}

install_ucs_test_appcenter_uninstall () {
	install_with_unmaintained ucs-test-appcenter-uninstall
}

create_DONT_START_UCS_TEST () {
	echo "-----------------------------------------------------------------------------------"
	echo "$@"
	echo "Creating /DONT_START_UCS_TEST"
	echo "-----------------------------------------------------------------------------------"
	touch /DONT_START_UCS_TEST
}

prevent_ucstest_on_fail () {
	local rv=0
	"$@" || {
		rv=$?
		create_DONT_START_UCS_TEST "FAILED: prevent_ucstest_on_fail $*"
	}
	return $rv
}

activate_ucsschool_devel_scope () {
	local COMPONENT="repository/online/component/ucsschool_DEVEL"
	ucr set "$COMPONENT/description=Development version of UCS@school packages" \
		"$COMPONENT/version=$(ucr get version/version)" \
		"$COMPONENT/server=${FTP_SCHEME}://${FTP_TEST_REPO}.${FTP_DOM}/" \
		"$COMPONENT=enabled"
}

activate_idbroker_devel_scope () {
	local COMPONENT="repository/online/component/idbroker_DEVEL"
	ucr set "$COMPONENT/description=Development version of UCS idbroker" \
		"$COMPONENT/version=current" \
		"$COMPONENT/server=${FTP_SCHEME}://${FTP_TEST_REPO}.${FTP_DOM}/" \
		"$COMPONENT=enabled"
}

activate_idbroker_repositories () {
	local rv=0
	case "${IDBROKER_RELEASE:-$UCSSCHOOL_RELEASE}" in
		appcenter.test)
			switch_to_test_app_center || rv=$?
			;;
		public)
			;;
		scope|*)
			activate_idbroker_devel_scope || rv=$?
			;;
	esac
	univention-app info
	return $rv
}


ucsschool_scope_enabled () {
	[ "${UCSSCHOOL_RELEASE:-scope}" = "scope" ]
}

activate_ucsschool_repositories () {
	local rv=0
	deb_to_sources >/etc/apt/sources.list.d/ucs-school-5.3.sources <<'__APT__'
deb [trusted=yes] http://omar.knut.univention.de/build2/ ucs_5.3-0-ucs-school-5.3/all/
deb [trusted=yes] http://omar.knut.univention.de/build2/ ucs_5.3-0-ucs-school-5.3/$(ARCH)/
__APT__
	return $rv

	case "${UCSSCHOOL_RELEASE:-scope}" in
		appcenter.test)
			switch_to_test_app_center || rv=$?
			;;
		public)
			;;
		scope|*)
			activate_ucsschool_devel_scope || rv=$?
			;;
	esac
	univention-app info
	return $rv
}

upgrade_ucsschool () {
	local rv=0 username
	if ! univention-app info | sed -ne 's/^Upgradable: //p' | tr ' ' '\n' | grep -qx ucsschool; then
		echo "upgrade_ucsschool: no newer UCS@school version available"
		univention-app info
		return 0
	fi
	username="$(ucr get tests/domainadmin/account | sed -e 's/uid=//' -e 's/,.*//')"
	univention-app upgrade ucsschool --noninteractive --username="$username" --pwdfile="$(ucr get tests/domainadmin/pwdfile)" || rv=$?
	univention-app info
	wait_for_reboot # TODO is this necessary?
	return $rv
}

install_ucsschool () {
	local rv=0

	# Bug #50690: ucs-school-webproxy would set this to yes. Which breaks our test environment
	ucr set --force dhcpd/authoritative=no
	# Bug #54228: run tests without stopping the notifier during imports, to detect problems
	ucr set --force ucsschool/stop_notifier=no

	activate_ucsschool_repositories || rv=$?

	# TODO: drop me after UCS 5.3 stabelization
	UCSSCHOOL_RELEASE=preview

	local admin_password="${1:-univention}"
	printf '%s' "$admin_password" >/tmp/univention
	set_administrator_dn_for_ucs_test
	set_administrator_password_for_ucs_test "$admin_password"

	case "${UCSSCHOOL_RELEASE:-scope}" in
		preview)
			echo "ucsschool" >>/var/cache/appcenter-installed.txt
			univention-install -y ucs-school-umc-installer || rv=$?
			install_apps 'ucsschool=999.0.0-staging' || rv=$?
			;;
		appcenter.test)
			install_apps ucsschool || rv=$?
			;;
		public)
			install_apps ucsschool || rv=$?
			;;
		scope|*)
			echo "install_ucsschool - DEBUG1"
			# Ensure ucsschool is a registered app
			echo "ucsschool" >>/var/cache/appcenter-installed.txt
			cat /etc/apt/sources.list.d/20_ucs-online-component.*
			univention-app install ucsschool --noninteractive --username Administrator --pwdfile /tmp/univention || rv=$?
			echo "install_ucsschool - DEBUG2"
			cat /etc/apt/sources.list.d/20_ucs-online-component.*
			;;
	esac
	return $rv
}

remove_s4connector_tests_and_mark_tests_manual_installed () {
	univention-remove --yes ucs-test-s4connector
	apt-mark manual 'ucs-test-*'
}

remove_adconnector_tests_and_mark_tests_manual_installed () {
	univention-remove --yes ucs-test-adconnector ucs-test-admember
	apt-mark manual 'ucs-test-*'
}

install_ucs_windows_tools () {
	install_with_unmaintained ucs-windows-tools
}

run_apptests () {
	local app
	# some tests create domaincontroller_master objects, the listener ldap_server.py
	# sets these objects as ldap/server/name ldap/master in the docker container
	# until this is fixed, force the variables in the docker container
	for app in $(< /var/cache/appcenter-installed.txt); do
		if [ -n "$(univention-app get "$app" DockerImage)" ]; then
			# shellcheck disable=SC2016
			univention-app shell "$app" bash -c '
			eval "$(ucr shell)"
			[ -n "${ldap_server_name:-}" && ucr set --force ldap/server/name="$ldap_server_name"
			[ -n "${ldap_master:-}" ] && ucr set --force ldap/master="$ldap_master"
			[ -n "${kerberos_adminserver:-}" ] && ucr set --force kerberos/adminserver="$kerberos_adminserver"
			'
		fi
	done

	run_tests -r apptest "$@"
}

run_minimal_tests () {
	run_tests -s checks "$@"
}

# shellcheck disable=SC2120
run_minimal_apptests () {
	run_apptests -s checks -s appcenter "$@"
}

run_appcenter_uninstall_tests () {
	run_tests -s appcenter-uninstall "$@"
}

umc_performance_settings () {
	ucr set umc/http/processes="$(nproc)" \
		apache2/server-limit=5003 \
		apache2/max-request-workers=5003 \
		apache2/min-spare-servers=20 \
		apache2/max-spare-servers=40 # \
		# umc/http/maxthreads=200 \
		# umc/http/requestqueuesize=200
	systemctl restart univention-management-console-server apache2
}

run_umc_performance_tests () {
	# univention-install -y libffi-dev python3-pip
	# pip3 install locust diskcache  # TODO: install via Debian in UCS 5.2
	# run_tests -s checks -s umc-performance -s end "$@"
	_run_tests -s umc-performance "$@"
}

run_admember_tests () {
	ad_member_fix_udm_rest_api
	run_tests -p skip_admember -p docker "$@"
}

run_keycloak_tests () {
	run_tests -s checks -s keycloak -s end "$@"
}

run_guardian_tests () {
	run_tests -s checks -s guardian -s end "$@"
}

setup_guardian_repo () {
	# configure the guardian branch repo + apt pin (idempotent, safe to call more than once)
	local branch
	[ -n "$GUARDIAN_BRANCH" ] || return 0
	branch="$(echo "$GUARDIAN_BRANCH" | slugify)"
	echo "deb [trusted=yes] http://omar.knut.univention.de/build2/git/guardian $branch main" | deb_to_sources | tee /etc/apt/sources.list.d/guardian.sources
	# pin the branch repo above the regular UCS repos so its packages win
	cat >/etc/apt/preferences.d/99guardian.pref <<__PREF__
Package: *
Pin: release o=Univention,n=$branch
Pin-Priority: 1002
__PREF__
	echo 'APT::Get::allow-downgrades "true";' >/etc/apt/apt.conf.d/99allow-downgrade
	apt-get -qq update
}

install_guardian () {
	setup_guardian_repo
	univention-install -y univention-guardian-server
}

install_guardian_tests () {
	setup_guardian_repo
	univention-install -y ucs-test-guardian
}

ad_member_fix_udm_rest_api () {  # workaround for Bug #50527
	ucr unset directory/manager/rest/authorized-groups/domain-admins
	univention-run-join-scripts --force --run-scripts 22univention-directory-manager-rest.inst
	deb-systemd-invoke restart univention-directory-manager-rest
}

run_adconnector_tests () {
	# Test if the failed Jenkins test are timing issues
	sed -i 's|AD_ESTIMATED_MAX_COMPUTATION_TIME=3|AD_ESTIMATED_MAX_COMPUTATION_TIME=16|' /usr/share/ucs-test/55_adconnector/adconnector.sh
	run_tests -s checks -s adconnector -s end "$@"
}

run_adconnector_and_s4connector_tests () {
	# Test if the failed Jenkins test are timing issues
	sed -i 's|AD_ESTIMATED_MAX_COMPUTATION_TIME=3|AD_ESTIMATED_MAX_COMPUTATION_TIME=16|' /usr/share/ucs-test/55_adconnector/adconnector.sh
	run_tests -s checks -s adconnector -s samba4 -s s4connector -s end "$@"
}

run_win_member_gpo_tests () {
	run_tests -r windows_gpo_test "$@"
}

run_windows_native_client_tests () {
	# tests that require a native windows client in the domain
	run_tests -r native_win_client "$@"
}

run_samba_dc_tests () {
	assert_join || return 1
	# just a test to make 81_diagnostic_checks.test happy
	samba-tool ntacl sysvolreset || true
	# Bug 48426
	/etc/init.d/samba restart
	local password="${1:-univention}"
	set_administrator_dn_for_ucs_test || return 1
	set_administrator_password_for_ucs_test "$password" || return 1
	install_ucs_test_checks_from_errata_test ucs-test-samba4 || return 1
	run_minimal_tests -s samba4
	return 0
}

run_ucsschool_tests () {
	local test_group="${1:?}" i
	declare -a test_args=()
	# following list have to be in sync with EC2Tools.groovy ==> addUASSinglEnvAxes/addUASMultiEnvAxes
	for i in base1 import1 import2 import3 import4 ; do
		[ "$test_group" != "$i" ] && test_args+=("--prohibit=ucsschool_${i}")
		if [ "$(echo "$test_group" | sed -re 's/[0-9]+$//')" == "import" ]; then
			# test_args+=("--section=checks")  # enable?
			test_args+=("--section=ucsschool")
			test_args+=("--section=ucsschool-import-lusd")
			test_args+=("--section=end")
		fi
	done

	# pass other arguments beside the first on
	local args=("$@")
	run_apptests --prohibit=SKIP-UCSSCHOOL "${args[@]:1}" "${test_args[@]}"
}

# run only tests with tag big_environment
run_tests_big_environment () {
	_run_tests -r big_environment "$@"
}

# the default is to run all test without the tags producttest and big_environment
run_tests () {
	_run_tests -p producttest -p big_environment "$@"
}

_run_tests () {
	if [ -e /DONT_START_UCS_TEST ] ; then
		echo "-----------------------------------------------------------------------------------"
		echo "File /DONT_START_UCS_TEST exists - skipping ucs-test!"
		echo "-----------------------------------------------------------------------------------"
		return 1
	fi
	if [ "${COVERAGE_REPORT:-}" = "true" ]; then
		GENERATE_COVERAGE_REPORT="--with-coverage --coverage-show-missing --coverage-output-directory=/var/log/univention/coverage"
	fi
	dpkg-query -W -f '${Status}\t${binary:Package}\t${Version}\n' > "packages-under-test.log"

	# check is ucs-test run is allowed
	if [ "${UCS_TEST_RUN:-}" = "false" ]; then
		echo "ucs-test disabled by env UCS_TEST_RUN=$UCS_TEST_RUN"
		return 0
	fi

	# TODO: remove this is just to make testing easier in the development phase
	deb_to_sources >/etc/apt/sources.list.d/99ucs-test.sources <<__APT__
deb [trusted=yes] http://omar.knut.univention.de/build2/ ucs_$(ucr get version/version)-0/all/
deb [trusted=yes] http://omar.knut.univention.de/build2/ ucs_$(ucr get version/version)-0/\$(ARCH)/
__APT__
	univention-upgrade --disable-app-updates --noninteractive --ignoreterm --ignoressh
	rm -f /etc/apt/sources.list.d/99ucs-test.sources

	wait_for_atd 600

	# Systems started from joined templates register their new IP addresses
	# one after the other; nscd may still cache the template address of a
	# system that was looked up before it re-registered (for up to an hour).
	nscd -i hosts || :

	# shellcheck disable=SC2086
	LANG=de_DE.UTF-8 ucs-test -E dangerous -F junit -l "ucs-test.log" $GENERATE_COVERAGE_REPORT "$@"
}

run_tests_with_parameters () {
	local s="${test_section:-}"
	case "$s" in
	all_sections|all*) s= ;;
	esac
	run_tests ${s:+-s "$s"} "$@"
}

run_join_scripts () {
	local admin_password="${1:-univention}"

	if [ "$(ucr get server/role)" = "domaincontroller_master" ]; then
		univention-run-join-scripts
	else
		printf '%s' "$admin_password" >/tmp/univention
		univention-run-join-scripts -dcaccount Administrator -dcpwd /tmp/univention
	fi
}

run_rejoin () {
	local admin_password="${1:-univention}"

	printf '%s' "$admin_password" >/tmp/univention
	if ! univention-join -dcaccount Administrator -dcpwd /tmp/univention; then
		# Later join scripts can fail in large environments if the replication can not keep up
		wait_for_replication "$(( 6 * 3600 ))" 60
		univention-install -y ucs-test-framework && python3 -c "import univention.testing.ucs_samba; univention.testing.ucs_samba.wait_for_s4connector(timeout=3600 * 24, delta_t=60)"
		univention-run-join-scripts -dcaccount Administrator -dcpwd /tmp/univention
	fi
}

do_reboot () {
	nohup shutdown -r now &
	sleep 1
	exit
}

assert_version () {
	local requested_version="${1:?UCS release}"
	local version version_version version_patchlevel

	eval "$(ucr shell '^version/(version|patchlevel)$')"
	version="$version_version-$version_patchlevel"
	echo "Requested version $requested_version"
	echo "Current version $version"
	[ "$requested_version" = "$version" ] &&
		return 0
	create_DONT_START_UCS_TEST "FAILED: assert_version $requested_version == $version"
	return 1
}

assert_minor_version () {
	local requested_version="${1:?UCS major.minor release}" version_version
	eval "$(ucr shell '^version/version$')"
	echo "Requested minor version $requested_version"
	echo "Current minor version $version_version"
	[ "$requested_version" = "$version_version" ] &&
		return 0
	create_DONT_START_UCS_TEST "FAILED: assert_minor_version $requested_version == $version_version"
	return 1
}

assert_join () {
	# sometimes univention-check-join-status fails because the ldap server is restarted
	# and not available at this moment, so try it three times
	local i
	for i in 1 2 3
	do
		univention-check-join-status &&
			return 0
		sleep 10
	done
	create_DONT_START_UCS_TEST "FAILED: univention-check-join-status"
	return 1
}

assert_adconnector_configuration () {
	[ -n "$(ucr get connector/ad/ldap/host)" ] &&
		return 0
	create_DONT_START_UCS_TEST "FAILED: assert_adconnector_configuration"
	return 1
}

assert_packages () {
	local package installed
	for package in "$@"
	do
		installed=$(dpkg-query -W -f '${status}' "$package")
		[ "$installed" = "install ok installed" ] &&
			continue
		create_DONT_START_UCS_TEST "Failed: package status of $package is $installed"
		return 1
	done
	return 0
}

assert_package_version () {
	# Make version strings comparable
	local package="${1:?}" min_version="${2:?}" get_newest="${3:-false}" version
	version="$(dpkg-query -W -f '${Version}' "$package")"
	# Check if current version is newer than minimum required version
	if dpkg --compare-versions "$version" lt "$min_version"
	then
		echo "Found version $version of $package installed, which is lower than $min_version."
		"$get_newest" ||
			return 1

		echo "Switching to test-appcenter now."
		switch_to_test_app_center
		add_ucsschool_dev_repo
		upgrade_to_latest
		univention-install -y "$package"
		version="$(dpkg-query -W -f '${Version}' "$package")"
		echo "Installed new version of $package: $version."
		# Checking if version is sufficient after installation of newer version
		if dpkg --compare-versions "$version" lt "$min_version"
		then
			echo "Newest available version is still lower than specified minimum version $min_version."
			return 1
		fi
	else
		echo "Wanted version already installed."
	fi
	return 0
}


set_administrator_dn_for_ucs_test () {
	local dn
	dn="$(univention-ldapsearch -LLL '(sambaSid=*-500)' 1.1 | sed -ne 's|dn: ||p')"
	ucr set tests/domainadmin/account="$dn"
	ucr set tests/domainadmin/username="$(ucr get tests/domainadmin/account | sed -e 's/uid=//' -e 's/,.*//')"
}

set_administrator_password_for_ucs_test () {
	local password="${1?password}" FN='/var/lib/ucs-test/pwdfile'
	install -m 0755 -o root -g root -d "${FN%/*}"
	printf '%s' "$password" >"$FN"
	ucr set tests/domainadmin/pwd="$password" tests/domainadmin/pwdfile?"$FN"
}

set_root_password_for_ucs_test () {
	local password="${1?password}" FN='/var/lib/ucs-test/root-pwdfile'
	install -m 0755 -o root -g root -d "${FN%/*}"
	printf '%s' "$password" >"$FN"
	ucr set tests/root/pwd="$password" tests/root/pwdfile?"$FN"
}

set_windows_localadmin_password_for_ucs_test () {
	ucr set \
		tests/windows/localadmin/name="${1?username}" \
		tests/windows/localadmin/pwd="${2?password}"
}

set_userpassword_for_administrator () {
	local password="${1?password}"
	local user="${2:-Administrator}"
	local lb
	lb="$(ucr get ldap/base)"

	local passwordhash
	passwordhash="$(mkpasswd -m sha-512 "$password")"
	echo "dn: uid=$user,cn=users,$lb
changetype: modify
replace: userPassword
userPassword: {crypt}$passwordhash
" | ldapmodify -x -D "cn=admin,$lb" -y /etc/ldap.secret
}


monkeypatch () {
	# this function can be used to monkeypatch all UCS@school systems before running the tests

	# Bug #42658: temporary raise the connection timeout which the UMC Server waits the module process to start
	[ -e /usr/lib/python3/dist-packages/univention/management/console/protocol/session.py ] && sed -i 's/if mod._connect_retries > 200:/if mod._connect_retries > 1200:/' /usr/lib/python3/dist-packages/univention/management/console/protocol/session.py
	deb-systemd-invoke restart univention-management-console-server

	# Bug #40419: UCS@school Slave reject: LDAP sambaSID != S4 objectSID == SID(Master)
	[ "$(hostname)" = "slave300-s1" ] && /usr/share/univention-s4-connector/remove_ucs_rejected.py "cn=master300,cn=dc,cn=computers,dc=autotest300,dc=test" || true
}

import_license () {
	if [ -e "/root/$(ucr get domainname).license" ]; then
		univention-license-import "/root/$(ucr get domainname).license"
		if univention-license-check; then
			return 0
		fi
	fi
	local users="${1:-50}"
	local lb
	lb="$(ucr get ldap/base)"
	# wait for server
	local server="license.univention.de" i
	for i in $(seq 1 100); do
		nc -w 3 -z "$server" 443 && break
		sleep 1
	done
	local attempt static=false
	for attempt in $(seq 1 5); do
		[ "$attempt" -gt 1 ] && sleep $((attempt * 10))
		rm -f ./ValidTest.license
		/root/shared-utils/license_client.py -u "$users" "${lb}" "$(date -d '+6 month' '+%d.%m.%Y')"
		grep -q '^dn: ' ./ValidTest.license 2>/dev/null && break
		# It looks like we have in some AD member setups problems with the DNS resolution. Try to use
		# the static variante (Bug #46448)
		if ! "$static"; then
			static=true
			ucr set "hosts/static/85.184.250.151=$server"
			nscd -i hosts
		fi
	done
	if "$static"; then
		ucr unset hosts/static/85.184.250.151
		nscd -i hosts
	fi
	univention-license-import ./ValidTest.license || return $?
	univention-license-check
	echo "license/base=$(ucr get license/base) uuid/license=$(ucr get uuid/license)"
}

umc_apps () {
	local version
	version=$(ucr get version/version)
	if [ "${version%%.*}" -ge 5 ]; then
		# umc appcenter with UCS 5.0
		python3 umc-appcenter.py "$@"
	else
		# legacy umc appcenter, needed for app release tests
		/root/shared-utils/apps.py "$@"
	fi
}

install_apps_via_umc () {
	local username=${1:?missing username} password=${2:?missing password} rv=0 app
	shift 2 || return $?
	univention-app update || return $?
	rm -f /var/cache/appcenter-installed.txt
	for app in "$@"; do
		# shellcheck disable=SC2153
		if [ -n "$MAIN_APP" ] && [ -n "$MAIN_APP_VERSION" ] && [ "$MAIN_APP" = "$app" ]; then
			umc_apps -U "$username" -p "$password" -a "$app" -v "$MAIN_APP_VERSION" || rv=$?
		else
			umc_apps -U "$username" -p "$password" -a "$app" || rv=$?
		fi
		echo "$app" >>/var/cache/appcenter-installed.txt
	done
	return $rv
}

install_apps_via_cmdline () {
	univention-app update || return $?
	local username=${1:?missing username} password=${2:?missing password} rv=0 app password_file
	shift 2 || return $?
	password_file="$(mktemp)"
	echo "$password" > "$password_file"
	for app in "$@"; do
		univention-app install --noninteractive --username "$username" --pwdfile "$password_file" "$app" || rv=$?
	done
	rm -f "$password_file"
	return $rv
}

update_apps_via_cmdline () {
	univention-app update || return $?
	local username=${1:?missing username} password=${2:?missing password} rv=0 app password_file
	shift 2 || return $?
	password_file="$(mktemp)"
	echo "$password" > "$password_file"
	for app in "$@"; do
		univention-app upgrade --noninteractive --username "$username" --pwdfile "$password_file" "$app" || rv=$?
	done
	rm -f "$password_file"
	return $rv
}

update_apps_via_umc () {
	local username=${1:?missing username} password=${2:?missing password} main_app=${3:?missing main_app} rv=0 app
	shift 3 || return $?

	# update the main app
	if [ -n "$MAIN_APP" ] && [ -n "$MAIN_APP_VERSION" ] && [ "$MAIN_APP" = "$main_app" ]; then
		umc_apps -U "$username" -p "$password" -a "$main_app" -v "$MAIN_APP_VERSION" -u || rv=$?
	else
		umc_apps -U "$username" -p "$password" -a "$main_app" -u || rv=$?
	fi

	# In app tests we want to check the new version of the main app.
	# And for the main app an update is required.
	# Additional apps can have updates, but if no update is
	# available, we just ignore this (-i)
	for app in "$@"; do
		[ "$app" = "$main_app" ] && continue
		if ! assert_app_is_installed_and_latest_or_specific_version "${app}"; then
			# try update, but do not except that an update is available
			if [ -n "$MAIN_APP" ] && [ -n "$MAIN_APP_VERSION" ] && [ "$MAIN_APP" = "$app" ]; then
				umc_apps -U "$username" -p "$password" -a "$app" -v "$MAIN_APP_VERSION" -u -i || rv=$?
			else
				umc_apps -U "$username" -p "$password" -a "$app" -u -i || rv=$?
			fi
		fi
	done

	return $rv
}

remove_apps_via_umc () {
	local username=${1:?missing username} password=${2:?missing password} rv=0 app
	local reverse=""
	shift 2 || return $?
	rm -f /var/cache/appcenter-uninstalled.txt
	# un-install in reverse order (requiredApps)
	for app in "$@"; do
		reverse="$app $reverse"
		echo "$app" >>/var/cache/appcenter-uninstalled.txt
	done
	for app in $reverse; do
		umc_apps -U "$username" -p "$password" -a "$app" -r || rv=$?
	done
	return $rv
}

assert_app_is_installed_and_latest_or_specific_version () {
	univention-app info
	local rv=0 app latest
	for app in "$@"; do
		if [ -n "$MAIN_APP" ] && [ -n "$MAIN_APP_VERSION" ] && [ "$MAIN_APP" = "$app" ]; then
			latest="$MAIN_APP"="$MAIN_APP_VERSION"
		else
			latest="$(/root/shared-utils/app-info.py -a "$app" -v)"
		fi
		univention-app info | grep -q "Installed: .*\b$latest\b.*" || rv=$?
	done
	return $rv
}

assert_app_is_installed_and_latest () {
	univention-app info
	local rv=0 app latest
	for app in "$@"; do
		latest="$(/root/shared-utils/app-info.py -a "$app" -v)"
		univention-app info | grep -q "Installed: .*\b$latest\b.*" || rv=$?
	done
	return $rv
}

assert_app_is_installed () {
	univention-app info
	local rv=0 app
	for app in "$@"; do
		univention-app info | grep -q "Installed: .*\b$app\b.*" || rv=$?
	done
	return $rv
}

assert_app_master_packages () {
	local rv=0 app
	# TODO
	# for app in "$@"; do
	return $rv
}

run_app_appliance_tests () {
	local app rv=0 add
	for app in "$@"; do
		assert_app_is_installed "$app" || return 1
		echo "$app" >>/var/cache/appcenter-installed.txt
		# check additinal apps too
		for add in $(univention-app get "$app" ApplianceAdditionalApps | sed -ne 's|ApplianceAdditionalApps: ||p' | sed 's|,| |g'); do
			assert_app_is_installed "$add" || return 1
			echo "$add" >>/var/cache/appcenter-installed.txt
		done
	done
	## install ucs-test from errata test
	#/root/activate-errata-test-scope.sh
	install_with_unmaintained ucs-test-appcenter ucs-test-checks || rv=$?
	# shellcheck disable=SC2119
	run_minimal_apptests || rv=$?
	return $rv
}

run_app_specific_test () {
	local app=${1:?missing app} password=${2:?missing password} rv=0
	set_administrator_dn_for_ucs_test
	set_administrator_password_for_ucs_test "$password"
	univention-app dev-test-setup || rv=$?
	univention-app dev-test \
		--appcenter-server "http://appcenter-test.software-univention.de/" \
		"$app" \
		--binddn "$(ucr get tests/domainadmin/account)" \
		--bindpwdfile "$(ucr get tests/domainadmin/pwdfile)" || rv=$?
	return $rv
}

add_tech_key_authorized_keys () {
	install -m0755 -o0 -g0 -d /root/.ssh
	echo 'ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABAQDKxi4dwmF9K7gV4JbQUmQ4ufRHcxYOYUHWoIRuj8jLmP1hMOqEmZ43rSRoe2E3xTNg+RAjwkX1GQmWQzzjRIYRpUfwLo+yEXtER1DCDTupLPAT5ulL6uPd5mK965vbE46g50LHRyTGZTbsh1A/NPD7+LNBvgm5dTo/KtMlvJHWDN0u4Fwix2uQfvCSOpF1n0tDh0b+rr01orITJcjuezIbZsArTszA+VVJpoMyvu/I3VQVDSoHB+7bKTPwPQz6OehBrFNZIp4zl18eAXafDoutTXSOUyiXcrViuKukRmvPAaO8u3+r+OAO82xUSQZgIWQgtsja8vsiQHtN+EtR8mIn tech' >>/root/.ssh/authorized_keys
}

assert_admember_mode () {
	# shellcheck source=/dev/null
	. /usr/share/univention-lib/admember.sh
	is_localhost_in_admember_mode
}

# start a local firefox and open umc portal page
start_portal_in_local_firefox () {
	systemctl stop univention-welcome-screen.service
	install_with_unmaintained --no-install-recommends univention-x-core univention-mozilla-firefox openbox
	X &
	DISPLAY=:0 openbox --config-file /etc/xdg/openbox/rc_no_shortcuts.xml &
	sleep 1
	DISPLAY=:0 firefox "http://$(hostname -f)/univention/portal" &
	sleep 10
	chvt 2
	sleep 1
}

postgres94_update () {
	postgres_update '9.4' '9.6'
}

prepare_domain_for_ucs50_postup () {
	postgres_update '9.6' '11'
}

prepare_domain_for_ucs52_postup () {
	postgres_update '11' '15'

	# ensure univention-object-identifier on all objects
	if [ "$(ucr get server/role)" = "domaincontroller_master" ]; then
		/usr/share/univention-ldap/univention-update-univention-object-identifier
	fi
}

prepare_domain_for_ucs53_postup () {
	postgres_update '15' '17'
	rabbitmq_import_definitions_after_ucs53
}

rabbitmq_reset_for_ucs53 () {
	# RabbitMQ 4 (UCS 5.3) doesn't start from 3.x (UCS 5.2) data
	command -v rabbitmqctl >/dev/null || { echo "rabbitmq not installed"; return 0; }
	rabbitmqctl export_definitions /var/lib/rabbitmq/definitions-pre-ucs53.json || return $?
	deb-systemd-invoke stop rabbitmq-server.service || return $?
	mv /var/lib/rabbitmq/mnesia "/var/lib/rabbitmq/mnesia.pre-ucs53"
}

rabbitmq_import_definitions_after_ucs53 () {
	[ -f /var/lib/rabbitmq/definitions-pre-ucs53.json ] || return 0
	deb-systemd-invoke start rabbitmq-server.service || return $?
	rabbitmqctl await_startup || return $?
	rabbitmqctl import_definitions /var/lib/rabbitmq/definitions-pre-ucs53.json || return $?
}

postgres_update () {
	local old="${1:?}" new="${2:?}"
	if ! dpkg -l | grep -q '^ii.*postgresql-'"$old"' '; then
		echo "postgresql-$old not installed"
		return 0
	fi
	[ -f /usr/sbin/univention-pkgdb-scan ] && chmod -x /usr/sbin/univention-pkgdb-scan
	systemctl stop postgresql.service
	rm -rf "/etc/postgresql/$new"
	apt-get install -y --reinstall "postgresql-$new"
	ucr set postgres${new}/autostart='yes'
	systemctl unmask postgresql@${new}-main.service
	pg_dropcluster "$new" main --stop
	systemctl start postgresql.service
	[ -e "/var/lib/postgresql/$new/main" ] && mv "/var/lib/postgresql/$new/main" "/var/lib/postgresql/$new/main.old"
	pg_upgradecluster "$old" main
	DEBIAN_FRONTEND='noninteractive' univention-install --yes "univention-postgresql-$new"
	ucr commit "/etc/postgresql/$new/main/"*
	chown -R postgres:postgres "/var/lib/postgresql/$new"
	[ ! -e /etc/postgresql/${new}/main/conf.d/ ] && mkdir /etc/postgresql/${new}/main/conf.d/ && chown postgres:postgres /etc/postgresql/${new}/main/conf.d/
	systemctl unmask postgresql.service
	systemctl restart postgresql.service
	[ -f /usr/sbin/univention-pkgdb-scan ] && chmod +x "/usr/sbin/univention-pkgdb-scan"
	pg_dropcluster "$old" main --stop
	DEBIAN_FRONTEND='noninteractive' apt-get purge --yes "postgresql-$old"
	systemctl restart postgresql.service

	pg_lsclusters | grep -qE "^${new}[[:space:]]+main[[:space:]]+5432[[:space:]]+online" || return 1
	su postgres -c "psql -p 5432 -d postgres -c 'SELECT 1'" >/dev/null || return 1
}

configure_umc_postgres () {
	su postgres -c "createdb umc"
	su postgres -c "/usr/bin/createuser umc"
	su postgres -c "psql umc -c \"ALTER ROLE umc WITH ENCRYPTED PASSWORD 'univention'\""
	su postgres -c "psql umc -c \"GRANT ALL ON SCHEMA public TO umc\""
	ucr set postgres17/pg_hba/config/host="umc umc 0.0.0.0/0 md5"
	service postgresql restart
	fqdn="$(ucr get hostname).$(ucr get domainname)"
	univention-management-console-settings set -u "postgresql+psycopg2://umc:univention@$fqdn:5432/umc"
}

dump_systemd_journal () {
	journalctl > /var/log/journalctl.log || echo "Could not dump systemd journal." >&2
}

add_hostname_to_juint_results () {
	local HOSTNAME
	: "${HOSTNAME:=$(hostname)}"
	sed -i "s|<testsuite\>[^<>]*\<name=\"|&${HOSTNAME}.|g;s|<testcase\>[^<>]*\<classname=\"|&${HOSTNAME}.|g" test-reports/*/*.xml
}

prepare_results () {
	add_tech_key_authorized_keys
	dump_systemd_journal
}

add_ucsschool_dev_repo () {
	local majorminor
	majorminor="$(ucr get version/version)"
	deb_to_sources << EOF > /etc/apt/sources.list.d/ucsschool-dev-repo.sources
deb [trusted=yes] http://omar.knut.univention.de/build2/ ucs_${majorminor}-0-ucs-school-${majorminor}/all/
deb [trusted=yes] http://omar.knut.univention.de/build2/ ucs_${majorminor}-0-ucs-school-${majorminor}/\$(ARCH)/
EOF
}

# deprecated (use add_extra_branch_repo)
add_branch_repository () {
	local extra_list="/root/apt-get-branch-repo.list"
	[ -s "$extra_list" ] ||
		return 0
	install -m644 "$extra_list" /etc/apt/sources.list.d/
	apt-get -qq update
}

slugify () {
	local -x LC_ALL=C
	tr '[:upper:]' '[:lower:]' |
		sed 's/[^a-z0-9]/-/g' |
		cut -b1-63 |
		sed 's/^-*//;s/-*$//'
}

# configure branch repository and apt prefs
add_extra_branch_repository () {
	local REPO_SERVER="http://omar.knut.univention.de/build2/git" repo_name
	if [ -n "$UCS_ENV_UCS_BRANCH" ]; then
		repo_name="$(echo "$UCS_ENV_UCS_BRANCH" | slugify)"
		echo "deb [trusted=yes] $REPO_SERVER/$repo_name git main" | deb_to_sources >"/etc/apt/sources.list.d/$repo_name.sources"
		cat >"/etc/apt/preferences.d/99$repo_name.pref" <<__PREF__
Package: *
Pin: release o=Univention,n=git
Pin-Priority: ${UCS_ENV_UCS_BRANCH_PRIORITY:-1002}
__PREF__
		echo 'APT::Get::allow-downgrades "true";' > /etc/apt/apt.conf.d/99allow-downgrade
		apt-get -qq update
	fi
}

restart_services_bug_47762 () {
	# https://forge.univention.org/bugzilla/show_bug.cgi?id=47762
	# The services needs to be restart otherwise they wouldn't bind
	# to the new IP address
	[ -x /etc/init.d/samba ] ||
		return 0
	/etc/init.d/samba restart
	sleep 15
}

# https://forge.univention.org/bugzilla/show_bug.cgi?id=48157
restart_umc_bug_48157 () {
	sleep 30
	deb-systemd-invoke restart univention-management-console-server || true
}

run_workarounds_before_starting_the_tests () {
	restart_services_bug_47762
	#restart_umc_bug_48157 # Bug is verified for now. Code can be removed if bug is closed.
}

sa_bug53751 () {
	# https://forge.univention.org/bugzilla/show_bug.cgi?id=47030
	# https://bugs.debian.org/cgi-bin/bugreport.cgi?bug=922499
	# https://forge.univention.org/bugzilla/show_bug.cgi?id=49575
	# https://bugs.debian.org/cgi-bin/bugreport.cgi?bug=920348
	local CFG='/etc/ca-certificates.conf'
	[ -f "$CFG" ] &&
		sed -i -e 's=^mozilla/DST_Root_CA_X3.crt=!&=' "$CFG" &&
		update-ca-certificates --certbundle ca-certificates.tmp &&
		mv /etc/ssl/certs/ca-certificates.tmp /etc/ssl/certs/ca-certificates.crt ||
		true

	local BASE='/var/lib/spamassassin/compiled' user='debian-spamd'
	have sa-update &&
		curl https://spamassassin.apache.org/updates/GPG.KEY | sa-update --import -
	have sa-update &&
		sa-update -vv &&
		su -c 'sa-compile' - "$user" &&
		systemctl try-restart spamassassin.service amavis.service
	[ -d "$BASE" ] &&
		find "$BASE" -not -user "$user" -exec chown -v "$user:" {} +
	:
}

fix_certificates53013 () { # <ip>
	# https://forge.univention.org/bugzilla/show_bug.cgi?id=53013
	local ip="${1:?}"
	ucr set ssl/default/hashfunction=sha256 ssl/default/bits=2048

	local hostname domainname ldap_base saml_idp_certificate_certificate saml_idp_certificate_privatekey ucs_server_sso_fqdn server_role ldap_hostdn
	eval "$(ucr shell hostname domainname ldap/base saml/idp/certificate/certificate saml/idp/certificate/privatekey ucs/server/sso/fqdn server/role ldap/hostdn)"
	local fqhn="${hostname:?}.${domainname:?}"

	# Renew host certificate
	univention-certificate update-expired || :
	univention-certificate revoke -name "${fqhn}" || :
	univention-certificate new -name "${fqhn}"

	systemctl try-restart slapd.service apache2.service univention-management-console-server.service || :

	[ -f /var/univention-join/joined ] || return 0

	# Overwrite IP address from KVM template with current IP
	univention-register-network-address --verbose --force --interface "$(ucr get interfaces/primary)"
	udm "computers/${server_role}" modify --dn "${ldap_hostdn}" --set ip="${ip}"
	udm dns/host_record modify --dn relativeDomainName="${ucs_server_sso_fqdn%%.*},zoneName=${ucs_server_sso_fqdn#*.},cn=dns,${ldap_base:?}" --set a="${ip}"
	nscd -i hosts || :

	# Renew SSO certificate
	[ -n "${ucs_server_sso_fqdn:-}" ] || return 0

	univention-certificate revoke -name "${ucs_server_sso_fqdn:?}" || :
	rm -f "${saml_idp_certificate_certificate:?}" "${saml_idp_certificate_privatekey:?}"
	univention-run-join-scripts --force --run-scripts 91univention-saml.inst 92univention-management-console-web-server

	return 0

	# Incomplete alternative: renew SSO certificate manually
	univention-certificate new -name "${ucs_server_sso_fqdn}"
	install -o root -g samlcgi -m 0644 "/etc/univention/ssl/${ucs_server_sso_fqdn}/cert.pem" "${saml_idp_certificate_certificate:?}"
	install -o root -g samlcgi -m 0640 "/etc/univention/ssl/${ucs_server_sso_fqdn}/private.key" "${saml_idp_certificate_privatekey:?}"
	/usr/share/univention-management-console/saml/update_metadata
	# TODO: /usr/share/univention-management-console/saml/idp/*.xml -> https:/${ucs/server/sso/fqdn}/simplesamlphp/saml2/idp/certificate
	# TODO: What else?
}

renew_expired_certificates () {
	# Renew expired SSL certificates in /etc/univention/ssl
	# Based on: https://help.univention.com/t/renewing-the-ssl-certificates/37
	echo "Checking for expired SSL certificates in /etc/univention/ssl..."

	local ssl_dir="/etc/univention/ssl"
	local has_expired=0

	# Check if we're on a master or have access to certificate management
	if [ ! -d "$ssl_dir/ucsCA" ]; then
		echo "Warning: Not a certificate authority, skipping certificate renewal"
		return 0
	fi

	cd "$ssl_dir" || return 1

	# Find and check all certificates for expiration
	while IFS= read -r cert_file; do
		if ! openssl x509 -checkend 0 -noout -in "$cert_file" 2>/dev/null; then
			echo "Found expired certificate: $cert_file"
			has_expired=1
		fi
	done < <(find . -name 'cert.pem' -type f)

	if [ "$has_expired" -eq 0 ]; then
		echo "No expired certificates found"
		return 0
	fi

	echo "Found expired certificates, starting renewal process..."

	# Backup old certificates
	local backup_dir="${ssl_dir}_$(date +%Y%m%d_%H%M%S)"
	echo "Creating backup at: $backup_dir"
	cp -a "$ssl_dir" "$backup_dir"

	# Renew root certificate
	echo "Renewing root CA certificate..."
	cd "$ssl_dir/ucsCA" || return 1
	local ssl_default_days
	ssl_default_days="$(ucr get ssl/default/days)"
	ssl_default_days="${ssl_default_days:-1825}"  # default to 5 years if not set

	openssl x509 -in CAcert.pem -out NewCAcert.pem -days "$ssl_default_days" \
		-passin file:"$ssl_dir/password" \
		-signkey private/CAkey.pem \
		-sha256 || return 1
	mv NewCAcert.pem CAcert.pem

	# Renew all computer certificates
	echo "Renewing all computer certificates..."
	local domainname
	eval "$(ucr shell domainname ssl/default/days)"
	ssl_default_days="${ssl_default_days:-1825}"

	cd "$ssl_dir" || return 1
	for i in *".${domainname}"; do
		if [ -d "$i" ]; then
			echo "Renewing certificate for: $i"
			univention-certificate renew -name "$i" -days "$ssl_default_days" || echo "Warning: Failed to renew $i"
		fi
	done

	# Set correct permissions
	echo "Setting correct permissions..."
	chgrp -R -h "DC Backup Hosts" "$ssl_dir" 2>/dev/null || true

	# Make certificate available via web
	echo "Making certificate available via web..."
	install -o root -g root -m 0644 "$ssl_dir/ucsCA/CAcert.pem" /var/www/ucs-root-ca.crt

	# Update certificate validity info
	echo "Updating certificate validity information..."
	/usr/sbin/univention-certificate-check-validity || true

	# Update CA certificates system-wide
	echo "Updating CA certificates..."
	update-ca-certificates -f || true

	# Restart services that use SSL certificates
	echo "Restarting SSL-dependent services..."
	systemctl try-restart slapd.service apache2.service univention-management-console-server.service 2>/dev/null || true

	echo "Certificate renewal completed successfully"
	return 0
}

fake_initial_schema () {
	[ "$(ucr get ldap/server/type)" = master ] && return
	[ -s /var/lib/univention-ldap/schema.conf ] && return
	local tmp
	tmp=$(mktemp)
	printf '# univention_dummy.conf\n\nldap/server/type: master' >"$tmp"
	UNIVENTION_BASECONF="$tmp" univention-config-registry filter \
		</etc/univention/templates/files/etc/ldap/slapd.conf.d/10univention-ldap-server_schema \
		>/var/lib/univention-ldap/schema.conf
	rm -f "$tmp"
}

online_fsresize () {
	# cloud-initramfs-growroot doesn't always work (bug #49337)
	# Try on-line resizing
	echo "Grow root partition"
	local root_device disk part_number
	root_device="$(readlink -f "$(df --output=source / | tail -n 1)")"
	disk="${root_device%[0-9]}"
	part_number="${root_device#"${disk}"}"
	growpart "$disk" "$part_number"
	resize2fs "$root_device"
}

winrm_config () {
	local domain=${1:?missing domain} password=${2:?missing password} user=${3:?missing user} client=${4:?missing client}
	echo -e "[default]\ndomain = ${domain}\npassword = ${password}\nuser = ${user}\nclient = ${client}" > /root/.ucs-winrm.ini
}

# setup for the ucs-$role kvm template (provisioned but not joined)
basic_setup_ucs_role () {
	local masterip="${1:?missing master ip}"
	local admin_password="${2:-univention}"
	# TODO
	#   ... recreate ssh keys ...
	# join non-master systems
	[ "$(ucr get server/role)" = "domaincontroller_master" ] &&
		return 0

	printf '%s' "$admin_password" > /tmp/univention.txt
	ucr set nameserver1="$masterip"
	univention-join -dcaccount Administrator -dcpwd /tmp/univention.txt || return 1
	# disabled in the joined templates, see template_disable_network_common
	systemctl enable univention-network-common.service
}

ucs-winrm () {
	local IMAGE="docker.software-univention.de/ucs-winrm"
	docker run --rm -v /etc/localtime:/etc/localtime:ro -v "$HOME/.ucs-winrm.ini:/root/.ucs-winrm.ini:ro" "$IMAGE" "$@"
}

wait_for_winrm () {
	local timeout=${1:-900}
	local steps=${2:-30}
	local timestamp
	timestamp=$(date +"%s")
	echo "Waiting for WinRM..."
	while ! ucs-winrm run-ps --cmd ipconfig; do
		if [ "$((timestamp+timeout))" -lt "$(date +"%s")" ]; then
			echo "ERROR: WinRM not reachable."
			return 1
		fi
		sleep "$steps"
	done
	return 0
}

add_extra_apt_scope () {
	local repo_name REPO_SERVER="http://omar.knut.univention.de/build2/git"
	local apt_file="/etc/apt/sources.list.d/99_extra_scope.sources.disabled" apt_lines

	# ignore if SCOPE == UCS_VERSION
	test -n "$UCS_VERSION" && test -n "$SCOPE"  && test "$SCOPE" = "$UCS_VERSION" && return

	apt_lines="$(mktemp)"
	case "$SCOPE" in
	'')
		return 0
		;;
	*://*)
		# support: deb [trusted=yes] http://omar.knut.univention.de/build2/git/fbest-12345-foo/ git main
		echo "deb [trusted=yes] $SCOPE"
		;;
	*/*)
		repo_name="$(echo "$SCOPE" | slugify)"
		echo "deb [trusted=yes] $REPO_SERVER/$repo_name git main"
		# allow downgrade
		echo 'APT::Get::allow-downgrades "true";' > /etc/apt/apt.conf.d/99allow-downgrade
		# pin repo
		echo 'Package: *' > "/etc/apt/preferences.d/99$repo_name.pref"
		echo "Pin: release o=Univention,n=git,l=$repo_name" >> "/etc/apt/preferences.d/99$repo_name.pref"
		echo "Pin-Priority: ${SCOPE_PIN_PRIORITY:-1005}" >> "/etc/apt/preferences.d/99$repo_name.pref"
		;;
	*)
		echo "deb [trusted=yes] http://omar.knut.univention.de/build2/ ucs_$(ucr get version/version)-0-$SCOPE/all/"
		echo "deb [trusted=yes] http://omar.knut.univention.de/build2/ ucs_$(ucr get version/version)-0-$SCOPE/\$(ARCH)/"
		;;
	esac >"$apt_lines"

	# add yet another repo, with a lower apt pinning prio
	# the idea is: we work on MR for a feature branch and we want all the
	# changes from the feature branch (BASE_SCOPE) and all the changes from the MR's to that
	# feature branch (SCOPE).
	if [ -n "$BASE_SCOPE" ] && [ "$BASE_SCOPE" != "$SCOPE" ]; then
		repo_name="$(echo "$BASE_SCOPE" | slugify)"
		# add as first entry
		echo -e "deb [trusted=yes] $REPO_SERVER/$repo_name git main\n$(cat "$apt_lines" 2>/dev/null)" >"$apt_lines"
		# allow downgrade
		echo 'APT::Get::allow-downgrades "true";' > /etc/apt/apt.conf.d/99allow-downgrade
		# pin repo prio 1001 (lower than SCOPE)
		cat >"/etc/apt/preferences.d/99$repo_name.pref" <<__PREF__
Package: *
Pin: release o=Univention,n=git,l=$repo_name
Pin-Priority: 1001
__PREF__
	fi

	# create sources list, but disabled, you are supposed to call "jenkins_updates" in your cfg to do the
	# actual upgrade see "jenkins_updates" why
	deb_to_sources <"$apt_lines" >"$apt_file"
	rm -f "$apt_lines"
}

deb_to_sources () { # Convert one-line APT entries "deb [trusted=yes] URI SUITE [COMPONENT...]" from stdin to DEB822 stanzas
	awk '
	/^[[:space:]]*(#|$)/ { next }
	{
		i = 2; trusted = 0
		if ($i == "[trusted=yes]") { trusted = 1; i++ }
		components = ""
		for (j = i + 2; j <= NF; j++) components = components (components ? " " : "") $j
		if (n++) print ""
		print "Types: " $1
		print "URIs: " $i
		print "Suites: " $(i + 1)
		if (components) print "Components: " components
		if (trusted) print "Trusted: yes"
	}'
}

create_version_file_tmp_ucsver () {
	local testing="${1:-false}"
	if [ "$testing" = "true" ]; then
		echo "ucsver=@%@version/version@%@-@%@version/patchlevel@%@+$(date +%Y-%m-%d)" | ucr filter>/tmp/ucs.ver
	elif [ "$testing" = "false" ]; then
		echo 'ucsver=@%@version/version@%@-@%@version/patchlevel@%@+e@%@version/erratalevel@%@' | ucr filter>/tmp/ucs.ver
	else
		return 1
	fi
}

# individualize KVM template
#  create computer account with same position/services/ucsschoolRoles as in template
#  configure new name
#  basic setup
#  restart some services/run some join scripts
change_template_hostname () {
	local hostname="${1:?missing hostname}"
	local primary_ip="${2:?missing primary ip}"
	local admin_password="${3:?missing admin password}"
	local new_fqdn rv=0 server_role old_hostdn old_hostname hostdn admin_user admin_userdn
	new_fqdn="$hostname.$(ucr get domainname)"
	server_role="$(ucr get server/role)"
	old_hostdn="$(ucr get ldap/hostdn)"
	old_hostname="$(ucr get hostname)"
	hostdn="$(ucr get ldap/hostdn | sed "s/^cn=[^,]*/cn=$hostname/")"
	admin_user="Administrator"
	admin_userdn="uid=$admin_user,cn=users,$(ucr get ldap/base)"
	admin_password_file=$(mktemp)
	echo "$admin_password" > "$admin_password_file"
	trap "rm -f '$admin_password_file'" EXIT

	# new name
	ucr set \
		"hostname=$hostname" \
		"ldap/hostdn=$hostdn" \
		"ldap/server/name=$new_fqdn" \
		"hosts/static/${primary_ip}=$(ucr get ldap/master)"

	# create new computer account, with the same position
	# password, services and ucsschool_roles
	udm "computers/$server_role" create \
		--binddn "$admin_userdn" \
		--bindpwdfile "$admin_password_file" \
		--position="${old_hostdn#*,}" \
		--set name="$hostname" \
		--set password="$(cat /etc/machine.secret)" \
		--set domain="$(ucr get domainname)" || rv=1
	while read -r service; do
		udm "computers/$server_role" modify --binddn "$admin_userdn" --bindpwdfile "$admin_password_file" --dn "$hostdn" --append service="$service"
	done < <(udm "computers/$server_role" list --filter name="$old_hostname" | sed -n 's/^  service: //p')
	while read -r school_role; do
		udm "computers/$server_role" modify --binddn "$admin_userdn" --bindpwdfile "$admin_password_file" --dn "$hostdn" --append ucsschoolRole="$school_role"
	done < <(udm "computers/$server_role" list --filter name="$old_hostname" | sed -n 's/^  ucsschoolRole: //p')
	while read -r os; do
		udm "computers/$server_role" modify --binddn "$admin_userdn" --bindpwdfile "$admin_password_file" --dn "$hostdn" --set operatingSystem="$os"
	done < <(udm "computers/$server_role" list --filter name="$old_hostname" | sed -n 's/^  operatingSystem: //p')
	while read -r osversion; do
		udm "computers/$server_role" modify --binddn "$admin_userdn" --bindpwdfile "$admin_password_file" --dn "$hostdn" --set operatingSystemVersion="$osversion"
	done < <(udm "computers/$server_role" list --filter name="$old_hostname" | sed -n 's/^  operatingSystemVersion: //p')

	# get new cert
	univention-fetch-certificate "$hostname" "$primary_ip" || rv=1

	# fix some templates
	[ -e /etc/bind/named.conf.samba4 ] && ucr commit /etc/bind/named.conf.samba4
	[ -e /etc/postgresql/pam_ldap.conf ] && ucr commit /etc/postgresql/pam_ldap.conf

	# systemctl try-restart univention-directory-listener.service univention-management-console-server.service apache2.service postgresql.service || [ $? -eq 5]
	for service in slapd univention-directory-listener univention-management-console-server apache2 postgresql; do
		if service "$service.service" status 2>/dev/null 1>/dev/null; then
			service "$service.service" restart || rv=1
		fi
	done

	# register ip and basic setup
	basic_setup_ucs_joined "$primary_ip" "$admin_password" || rv=1
	wait_for_replication 100 5

	printf '%s' "$admin_password" > /tmp/join_pwd
	univention-run-join-scripts -dcaccount "$admin_user" -dcpwd /tmp/join_pwd --force --run-scripts 05univention-bind || rv=1

	# update ucs-sso
	case "$server_role" in
	domaincontroller_backup)
		systemctl stop nscd.service
		univention-run-join-scripts -dcaccount "$admin_user" -dcpwd /tmp/join_pwd --force --run-scripts 91univention-saml || rv=1
		univention-run-join-scripts -dcaccount "$admin_user" -dcpwd /tmp/join_pwd --force --run-scripts 92univention-management-console-web-server || rv=1
		systemctl start nscd.service
		# Create kerberos principal for ldap/hostname.domainname
		udm kerberos/kdcentry create --binddn "$admin_userdn" --bindpwdfile "$admin_password_file" \
			--ignore_exists --position "cn=kerberos,$(ucr get ldap/base)" \
			--set name="ldap/${new_fqdn}" --set generateRandomPassword=1 || rv=1
		kadmin -l ext "ldap/${new_fqdn}@$(ucr get kerberos/realm)"
		;;
	esac

	[ -e "/usr/lib/univention-install/40ucs-school-import-http-api.inst" ] &&
		univention-run-join-scripts -dcaccount "$admin_user" -dcpwd /tmp/join_pwd --force --run-scripts  40ucs-school-import-http-api

	rm -f /tmp/join_pwd

	univention-directory-listener-ctrl resync univention-saml-servers umc-service-providers || rv=1

	return $rv
}

register_network_address () {
	local rv=0 i
	systemctl is-failed univention-management-console-server && systemctl restart univention-management-console-server
	for ((i=1; i<=5; i++)); do
		univention-register-network-address --verbose --force --interface "$(ucr get interfaces/primary)" 2>/tmp/univention-register-network-address.stderr.$$ && rv=0 && break
		if [ -e /tmp/univention-register-network-address.stderr.$$ ]; then
			cat /tmp/univention-register-network-address.stderr.$$
			# sometimes univention-network-common.service works during boot,
			# in this case the ip is already changed, ignore this error here
			grep "The IP address is already in use by host record.*$(ucr get hostname)" /tmp/univention-register-network-address.stderr.$$  && rv=0 && break
		fi
		rv=1
		sleep 20
	done
	rm -f /tmp/univention-register-network-address.stderr.$$
	return $rv
}

keycloak_sso_fqdn () {
	local fqdn
	fqdn="$(ucr get keycloak/server/sso/fqdn)"
	# the app falls back to this default if the variable is unset
	[ -n "$fqdn" ] || fqdn="ucs-sso-ng.$(ucr get domainname)"
	echo "$fqdn"
}

# the current IP addresses of all keycloak servers, as registered in LDAP
keycloak_sso_ips () {
	univention-ldapsearch -LLL univentionService=keycloak aRecord | sed -n 's/^aRecord: //p'
}

update_keycloak_sso_dns_record () {
	# Rebuild the DNS record of the keycloak SSO fqdn (usually ucs-sso-ng) from
	# LDAP. In a machine created from a KVM template the record still holds the
	# IP addresses the keycloak servers had when the template was created, and
	# nothing updates it afterwards (the keycloak join script only adds the
	# local IP at install time).
	# The IP addresses of the keycloak servers themselves have already been
	# fixed at this point by univention-register-network-address, so LDAP is the
	# authoritative source here. Deriving the record from it is idempotent and
	# does not depend on finding the old IP address anywhere.
	local rv=0 sso_fqdn sso_hostname sso_domain ldap_base ip
	local -a ips=() values=()

	sso_fqdn="$(keycloak_sso_fqdn)"
	sso_hostname="${sso_fqdn%%.*}"
	sso_domain="${sso_fqdn#*.}"
	ldap_base="$(ucr get ldap/base)"

	# The search below reads from the local LDAP. On a backup that is a replica,
	# which may not have seen the IP addresses just registered by
	# univention-register-network-address yet - neither the ones of the other
	# keycloak servers nor the one of this host itself. Wait for the local
	# listener to catch up, otherwise the record gets rebuilt from stale
	# addresses.
	wait_for_replication || rv=1

	while read -r ip; do
		[ -n "$ip" ] || continue
		ips+=("$ip")
		values+=("--set" "a=$ip")
	done < <(keycloak_sso_ips)

	if [ "${#ips[@]}" -eq 0 ]; then
		echo "no keycloak server found in LDAP, not updating '$sso_fqdn'"
		return 0
	fi

	echo "updating '$sso_fqdn' to ${ips[*]}"
	udm dns/host_record modify \
		--dn "relativeDomainName=$sso_hostname,zoneName=$sso_domain,cn=dns,$ldap_base" \
		"${values[@]}" || rv=1

	return $rv
}

# Systems cloned from a joined template boot with the template's view of the
# network: univention-network-common.service cannot reach the primary, which
# has a new address as well, and fails. The non-primary templates therefore
# ship with the service disabled (call this before they are shut down), and
# basic_setup_ucs_joined / basic_setup_ucs_role enable it again once the
# primary is reachable. The primary keeps it: it can always reach itself.
template_disable_network_common () {
	[ "$(ucr get server/role)" = "domaincontroller_master" ] && return 0
	systemctl disable univention-network-common.service
}

# enable univention-network-common.service and let it register the address;
# also works with templates built before it was disabled there
enable_network_common () {
	systemctl enable univention-network-common.service
	systemctl restart univention-network-common.service ||
		systemctl status --no-pager univention-network-common.service
}

basic_setup_ucs_joined () {
	local masterip="${1:?missing master ip}"
	local admin_password="${2:-univention}"
	local rv=0 server_role ldap_base domain current_ip master_fqdn static_key

	admin_password_file=$(mktemp)
	echo "$admin_password" > "$admin_password_file"
	trap "rm -f '$admin_password_file'" EXIT
	server_role="$(ucr get server/role)"
	ldap_base="$(ucr get ldap/base)"
	domain="$(ucr get domainname)"
	master_fqdn="$(ucr get ldap/master)"

	case "$server_role" in
	domaincontroller_master)
		# sometimes univention-network-common.service fails on the
		# primary for yet unknown reasons, make sure to update the ip address
		local current_ip
		current_ip="$(udm dns/host_record list --filter name="$(ucr get hostname)" | sed -n 's/^\W*a: //p')"
		if [ -n "$current_ip" ] && [ "$current_ip" != "$masterip" ]; then
			register_network_address || rv=1
		fi
		;;
	*)
		# TODO
		#  ... recreate ssh keys ...
		# fix ip on non-master systems
		# reach the primary by name until its dns record has been fixed, the
		# entry is removed again at the end of this function
		ucr set "hosts/static/${masterip}=$master_fqdn"
		if [ "$(ucr get server/role)" = "memberserver" ]; then
			ucr set nameserver1="$masterip"
		else
			ucr set ldap/server/ip="$(ucr get "interfaces/$(ucr get interfaces/primary)/address")"
		fi
		ucr unset nameserver2
		deb-systemd-invoke restart univention-directory-listener || rv=1
		register_network_address || rv=1
		systemctl restart nscd.service || rv=1
		# wait until the master fqdn actually resolves to the new IP
		wait_for_dns_value "$master_fqdn" "$masterip" || rv=1
		# the primary is reachable now: let the service register the address
		enable_network_common
		;;
	esac

	# fix the keycloak SSO record (ucs-sso-ng)
	case "$server_role" in
	domaincontroller_master|domaincontroller_backup)
		update_keycloak_sso_dns_record || rv=1
		;;
	esac

	# fix samba/dns settings on samba DC's
	# hacky approach, save the old ip addresses during template creation
	# and fix dns settings until https://forge.univention.org/bugzilla/show_bug.cgi?id=54189
	# is fixed
	if [ -e /var/lib/samba/private/sam.ldb ]; then
		local old_ip ip binddn
		ldap_base="$(ucr get ldap/base)"
		old_ip="$(ucr get internal/kvm/template/old/ip)"
		ip="$(ucr get interfaces/eth0/address)"
		binddn="uid=Administrator,cn=users,$ldap_base"

		if [ -n "$old_ip" ]; then
			udm dns/host_record modify --binddn "$binddn" --bindpwdfile "$admin_password_file" \
				--dn "relativeDomainName=ForestDnsZones,zoneName=$domain,cn=dns,$ldap_base" \
				--append a="$ip" --remove a="$old_ip"
			udm dns/host_record modify --binddn "$binddn" --bindpwdfile "$admin_password_file" \
				--dn "relativeDomainName=DomainDnsZones,zoneName=$domain,cn=dns,$ldap_base" \
				--append a="$ip" --remove a="$old_ip"
			udm dns/host_record modify --binddn "$binddn" --bindpwdfile "$admin_password_file" \
				--dn "relativeDomainName=gc._msdcs,zoneName=$domain,cn=dns,$ldap_base" \
				--append a="$ip" --remove a="$old_ip"
			udm dns/host_record modify --binddn "$binddn" --bindpwdfile "$admin_password_file" \
				--dn "relativeDomainName=ucs-sso,zoneName=$domain,cn=dns,$ldap_base" \
				--append a="$ip" --remove a="$old_ip"
			udm dns/forward_zone modify --binddn "$binddn" --bindpwdfile "$admin_password_file" \
				--dn "zoneName=$domain,cn=dns,$ldap_base" \
				--remove a="$old_ip" --append a="$ip"
		fi

		# update primary ip
		if [ "$(ucr get server/role)" != "domaincontroller_master" ]; then
			local master old_ip_master
			master="$(ucr get ldap/master)"
			old_ip_master="$(dig +short "$master")"
			if [ -n "$old_ip_master" ]; then
				samba-tool dns update -U"Administrator%$admin_password" localhost "$domain" "${master%%.*}" A "$old_ip_master" "$masterip"
				/etc/init.d/samba restart || rv=1
			fi
		fi
	fi
	case "$server_role" in
	domaincontroller_master|domaincontroller_backup|domaincontroller_slave)
		# Make sure the local ldap replica has caught up with all pending
		# changes (the master's new IP and this host's own newly registered
		# record) before pulling the zone into bind. Otherwise the retransfer
		# below caches a zone that is still missing this host's own new IP.
		wait_for_replication || rv=1
		# reload the ldap backend (port 7777) so it re-reads the fresh records
		# from the local replica instead of serving records it cached during
		# the earlier restart, before replication had completed
		systemctl try-restart univention-bind-ldap.service || rv=1
		# Flush old ip's from bind. The proxy (port 53) slaves the zone from the
		# local ldap backend (port 7777), which in turn reads the records from
		# the local slapd replica. A single retransfer can re-cache an old IP,
		# so retry until bind resolves the master, this host itself and the
		# keycloak SSO fqdn to their new IPs.
		local master myfqdn myip timestamp resolved sso_fqdn=""
		local -a sso_ips=()
		master="$(ucr get ldap/master)"
		myfqdn="$(ucr get hostname).$domain"
		myip="$(ucr get "interfaces/$(ucr get interfaces/primary)/address")"
		# the SSO record has just been rewritten above, wait for it as well.
		# Only on the roles that update it, on a replica it may not have been
		# fixed by the primary yet.
		case "$server_role" in
		domaincontroller_master|domaincontroller_backup)
			readarray -t sso_ips < <(keycloak_sso_ips)
			[ "${#sso_ips[@]}" -eq 0 ] || sso_fqdn="$(keycloak_sso_fqdn)"
			;;
		esac
		timestamp=$(date +"%s")
		echo "Retransferring '$domain.' until bind resolves '$master' to '$masterip', '$myfqdn' to '$myip'${sso_fqdn:+ and '$sso_fqdn' to ${sso_ips[*]}}..."
		while :; do
			resolved=true
			[ "$(dig +short "$master" | tail -1)" = "$masterip" ] || resolved=false
			[ "$(dig +short "$myfqdn" | tail -1)" = "$myip" ] || resolved=false
			[ -z "$sso_fqdn" ] || dns_resolves_to "$sso_fqdn" "${sso_ips[@]}" || resolved=false
			"$resolved" && break
			if [ "$((timestamp+120))" -lt "$(date +"%s")" ]; then
				echo "ERROR: bind did not resolve to the new IPs after 120s ('$master' -> $(dig +short "$master"), '$myfqdn' -> $(dig +short "$myfqdn")${sso_fqdn:+, '$sso_fqdn' -> $(dig +short "$sso_fqdn" | tr '\n' ' ')})."
				rv=1
				break
			fi
			/usr/sbin/rndc retransfer "$domain."
			sleep 3
		done
		;;
	esac

	# The static entry for the primary was only needed while dns still served
	# the old address. Drop it once dns answers on its own, it must not survive
	# into a template built by a scenario which runs this function: the next
	# clone of that template gets a different address and adds a second entry,
	# and /etc/hosts, which is consulted before dns and lists the entries
	# sorted by variable name, then keeps answering with the address of the
	# environment the template was built in.
	if [ "$server_role" != "domaincontroller_master" ] && dns_resolves_to "$master_fqdn" "$masterip"; then
		while read -r static_key; do
			echo "removing static entry '$static_key' for '$master_fqdn'"
			ucr unset "$static_key"
		done < <(ucr search --brief --non-empty '^hosts/static/' |
			awk -F ': ' -v fqdn="$master_fqdn" '{
				split($2, names, " ")
				for (i in names) if (names[i] == fqdn) { print $1; next }
			}')
		nscd -i hosts || true
	fi

	return $rv
}

# add entry to ssh environment to pass variables via env
add_to_ssh_environment () {
	local entry="${1:?missing entry}"
	# add newline if missing
	[ -n "$(tail -c1 /root/.ssh/environment)" ] && printf '\n' >>/root/.ssh/environment
	echo "$entry" >> /root/.ssh/environment
}

# make env file available in ssh session
set_env_variables_from_env_file () {
	local env_file="${1:?missing env file}" entry
	while read -r entry; do
		add_to_ssh_environment "$entry"
	done < "$env_file"
	return 0
}

copy_test_data_cache () {
	univention-install -y sshpass
	local root_password="${1:?missing root password}" ip
	shift
	for ip in "$@"; do
		sshpass -p "$root_password" scp -r  -o StrictHostKeyChecking=no -o UpdateHostKeys=no /var/lib/test-data root@"$ip":/var/lib/ || return 1
	done
}

# create python diskcache for users and groups
# (used in performance template job)
create_and_copy_test_data_cache () {
	univention-install -y python3-diskcache
	python3 - <<"EOF" || return 1
from diskcache import Index
from univention.udm import UDM

udm = UDM.admin().version(3)
udm_users = udm.get("users/user")
udm_groups = udm.get("groups/group")
users_db = Index("/var/lib/test-data/users")
groups_db = Index("/var/lib/test-data/groups")

for user in udm_users.search():
    if "hidden" not in user.props.objectFlag:
        users_db.update(
            {
                user.props.username: {
                    "dn": user.dn,
                    "username": user.props.username,
                    "password": "univention",
                }
            }
        )

for group in udm_groups.search():
    groups_db.update(
        {
            group.props.name: {
                "name": group.props.name,
                "dn": group.dn,
            }
        }
    )

users_db.cache.close()
groups_db.cache.close()
EOF
	copy_test_data_cache "$@"
}

cleanup_translog () {
	deb-systemd-invoke stop univention-directory-listener univention-directory-notifier || return 1
	/usr/share/univention-directory-notifier/univention-translog stat || return 1
	/usr/share/univention-directory-notifier/univention-translog prune -1000 || return 1
}

performance_template_settings () {
	local mdb_maxsize="${1:-12884901888}"
	ucr set \
		directory/manager/user/primarygroup/update=false \
		nss/group/cachefile/invalidate_interval="#" \
		ldap/database/mdb/maxsize="$mdb_maxsize" \
		listener/cache/mdb/maxsize="$mdb_maxsize" \
		slapd/backup=disabled
}

openldap_bdb_to_mdb () {
	local check_file
	if [ -x "/usr/sbin/slapd" ] && [ "bdb" = "$(ucr get ldap/database/type)" ]; then
		check_file="$(mktemp)"
		curl https://git.knut.univention.de/univention/dev/ucs/-/raw/preview/5.1-0/base/univention-updater/script/check.sh > "$check_file"
		bash -x "$check_file" migrate_openldap_bdb
	fi
}

migrate_postgresql_11_to_15 () {
  if dpkg -l univention-postgresql-11 | grep ^ii; then
    [ -f /usr/sbin/univention-pkgdb-scan ] && chmod -x /usr/sbin/univention-pkgdb-scan
    service postgresql stop
    rm -rf /etc/postgresql/15
    apt-get install --reinstall postgresql-15
    ucr set postgres15/autostart='yes'
    systemctl unmask postgresql@15-main.service
    pg_dropcluster 15 main --stop
    service postgresql start
    [ -e /var/lib/postgresql/15/main ] && mv /var/lib/postgresql/15/main /var/lib/postgresql/15/main.old
    pg_upgradecluster 11 main
    univention-install --yes univention-postgresql-15
    ucr commit /etc/postgresql/15/main/*
    chown -R postgres:postgres /var/lib/postgresql/15
    [ ! -e /etc/postgresql/15/main/conf.d/ ] && mkdir /etc/postgresql/15/main/conf.d/ && chown postgres:postgres /etc/postgresql/15/main/conf.d/
    service postgresql restart
    [ -f /usr/sbin/univention-pkgdb-scan ] && chmod +x /usr/sbin/univention-pkgdb-scan
    else
    echo "PostgreSQL 11 not installed. Nothing to migrate"
  fi
}

enable_recyclebin_globally () {
	ucr set listener/module/recyclebin/deactivate=false
	systemctl restart univention-directory-listener

	eval "$(univention-config-registry shell ldap/base)"
	univention-directory-manager policies/recyclebin create \
		--ignore_exists \
		--position "cn=recyclebin,cn=policies,$ldap_base" \
		--set name="default-ucs-test-recyclebin" \
		--set retention_days="180" \
		--set enabled=TRUE \
		--append ignored_object_classes="ucsschoolExam" \
		--append udm_modules="users/user" \
		--append udm_modules="groups/group" || true

	univention-directory-manager container/dc modify \
		--dn "$ldap_base" \
		--policy-reference "cn=default-ucs-test-recyclebin,cn=recyclebin,cn=policies,$ldap_base"
}

################################################################################
# performance measurement to syslog
#
# this code is meant to use log program from the environment variable `LOGGER`
# and defaults to the `logger` utility without any parameters. Since the system
# log can already be distributed across several hosts, it is relatively simple
# and stable compared to a database logging mechanism. Because the risk to
# avoid is, that remote logging could eventually break our tests.
#
# In its default configuration all messages can be extracted from the log with:
#     journalctl -t root
# where `root` is called 'the identifier', the enitity to place the message
# in syslog. This can be renamed, e.g. to foo as in
#     export LOGGER='logger -t foo'
# before running utils.sh.
#
################################################################################

START="$(date +%s%N)"

log_reset_timer () {
	START=$(date +%s%N)
}

log_call_stack () {
	local i caller
	for ((i=0; i<10; i++))
	do
		caller="$(caller "$i")" || break
		echo "$i: $caller"
	done
}

log_execution_time () {
	${LOGGER:-logger} "$BASH_EXECUTION_STRING needed $(( ($(date +%s%N) - START) / 1000000)) ms"
}

remove_net_installer () {
  univention-remove --purge -y univention-net-installer
  univention-remove --purge -y univention-net-installer-daemon
}

# trap log_execution_time EXIT

enable_core_dumps () {
	univention-install -y systemd-coredump
	mkdir -p /etc/systemd/coredump.conf.d
	cat >/etc/systemd/coredump.conf.d/ucs-test.conf <<EOF
[Coredump]
Storage=external
Compress=yes
ProcessSizeMax=8G
ExternalSizeMax=8G
EOF

	systemctl daemon-reload
	systemctl restart systemd-coredump.socket
}

# vim:set filetype=sh ts=4:
