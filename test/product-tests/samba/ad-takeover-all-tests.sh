# SPDX-FileCopyrightText: 2025-2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

# shellcheck shell=bash

#    Nach der erfolgreichen Durchführung des AD Takeover, wie in der Wiki-Dokumentation beschrieben, sollten folgende Punkte geprüft werden:
#  done via WinRM:      Login am übernommenen Windows-Client mit einem übernommenen Benutzer
#  done(server side)          GPOs müssen korrekt angewendet werden.
#            Passwortänderung muss funktionieren.
#  done:      Login am übernommenen Windows-Client als "Domänen\Administrator"
#            Gruppenrichtlinienverwaltung (GPMC) starten, neue GPO anlegen.
#            AD Benutzer&Computer: Neuen Benutzer anlegen.
#            Name des Windows-Clients ändern, dann reboot, Client-Anmeldung als neuer Benutzer: GPO Auswertung OK?
#        Login an UMC als Administrator
#  done:      Login an UMC als weiteres Mitglied der AD-Gruppe "Domain Admins" / "Domänen Administratoren".
#  done:    Anlegen eines neuen Benutzers per UMC, Anmeldung mit dem neuen Benutzer am Windows Client
#  done:      Joinen eines weiteren Windows Clients in die (UCS-)Domäne, Anmeldung als übernommener Benutzer
# Bug #57862: the Samba DC must run at the functional level of the AD domain taken over
check_function_level () {
	set -e -x
	local expected="${1:?missing functional level, e.g. 2016}"
	test "$(ucr get samba4/function/level)" = "$expected"
	grep -E "^\s*ad dc functional level\s*=\s*${expected}$" /etc/samba/smb.conf
	samba-tool domain level show | grep -E "^Domain function level: \(Windows\) ${expected//_/ }$"
	samba-tool domain level show | grep -E "^Lowest function level of a DC: \(Windows\) ${expected//_/ }$"
	# UCR policy for additional Directory Nodes (Backup/Replica) joining later
	local ldap_base policy_dn
	ldap_base="$(ucr get ldap/base)"
	policy_dn="cn=samba4-function-level,cn=config-registry,cn=policies,$ldap_base"
	univention-ldapsearch -LLL -o ldif-wrap=no -b "$policy_dn" -s base dn | grep -Fxi "dn: $policy_dn"
	univention-ldapsearch -LLL -o ldif-wrap=no -b "cn=dc,cn=computers,$ldap_base" -s base univentionPolicyReference | grep -Fxi "univentionPolicyReference: $policy_dn"
	# applied to this host via the UCR ldap layer
	grep -Fx "samba4/function/level: $expected" /etc/univention/base-ldap.conf
}

# Bug #57862: a Samba DC joining after the takeover must run at the functional level of the domain
check_replica_function_level () {
	set -e -x
	local expected="${1:?missing functional level, e.g. 2016}" admin_password="${2:?missing Administrator password}" level_number
	case "$expected" in
	2008_R2) level_number=4 ;;
	2012) level_number=5 ;;
	2012_R2) level_number=6 ;;
	2016) level_number=7 ;;
	*) echo "unsupported functional level $expected" >&2; return 1 ;;
	esac
	# set via the UCR policy samba4-function-level (UCR ldap layer) during the join
	grep -Fx "samba4/function/level: $expected" /etc/univention/base-ldap.conf
	test "$(ucr get samba4/function/level)" = "$expected"
	grep -E "^\s*ad dc functional level\s*=\s*${expected}$" /etc/samba/smb.conf
	# Samba refuses to start if 'ad dc functional level' is lower than the domain functional level
	if grep -F "Refusing to start as smb.conf 'ad dc functional level'" /var/log/samba/log.samba; then
		return 1
	fi
	# the running DC answers at the expected level
	ldbsearch -H ldap://127.0.0.1 -U "Administrator%$admin_password" -s base -b "" domainFunctionality domainControllerFunctionality >/tmp/rootdse.ldif
	cat /tmp/rootdse.ldif
	grep -Fx "domainFunctionality: $level_number" /tmp/rootdse.ldif
	grep -Fx "domainControllerFunctionality: $level_number" /tmp/rootdse.ldif
	# includes this DC's own NTDS Settings object
	samba-tool domain level show | grep -E "^Lowest function level of a DC: \(Windows\) ${expected//_/ }$"
	samba-tool drs showrepl --summary
}


check_ad_takeover () {
	set -e -x

	# shellcheck source=utils.sh
	. product-tests/samba/utils.sh
	eval "$(ucr shell ldap/base)"

	# Bug 46858 (missing samba restart) -> TODO
	/etc/init.d/samba restart
	sleep 20

	# Login am übernommenen Windows-Client mit einem übernommenen Benutzer
	# GPOs müssen korrekt angewendet werden.
	# Login am übernommenen Windows-Client als "Domänen\Administrator"
	ucs-winrm check-applied-gpos --client "$WIN1" --username 'Administrator' --userpwd "$AD_PASSWORD" \
		--usergpo 'TestGPOUser' --usergpo 'Default Domain Policy' --computergpo 'TestGPOMachine' --computergpo 'Default Domain Policy'
	for user in 1 3 150 1000 1500; do
		ucs-winrm check-applied-gpos --client "$WIN1" --username "benutzer$user" --userpwd 'Univention@99' \
		--usergpo 'TestGPOUser' --usergpo 'Default Domain Policy'
		check_user_in_ucs "benutzer$user" "Univention@99"
	done
	for i in $(seq 1 40); do
		udm groups/group list --filter name="gruppe$i" | grep "^DN: "
	done
	for i in $(seq 1 1500); do
		udm users/user list --filter username="benutzer$i" | grep "^DN: "
		groupindex=$((i % 40 + 1))
		check_user_in_group "benutzer$i" "gruppe$groupindex"
	done
	# TODO check group membership

	# Passwortänderung muss funktionieren
	new_password='üUnivention@90809098798'
	ucs-winrm change-user-password --domainuser benutzer11 --userpassword "$new_password" --client "$WIN1"
	ucs-winrm domain-user-validate-password --domainuser benutzer11 --domainpassword "$new_password" --client "$WIN1"
	check_user_in_ucs benutzer11 "$new_password"

	# Gruppenrichtlinienverwaltung (GPMC) starten, neue GPO anlegen.
	# Name des Windows-Clients ändern, dann reboot
	ucs-winrm create-gpo --name NewGPO --comment "testing new GPO in domain" --client "$WIN1" --credssp
	ucs-winrm link-gpo --name NewGPO --target "$ldap_base" --client "$WIN1" --credssp
	ucs-winrm run-ps --client "$WIN1" --credssp \
		--cmd 'set-GPPrefRegistryValue -Name NewGPO -Context User -key "HKCU\Environment" -ValueName NewGPO -Type String -value NewGPO -Action Update' --client "$WIN1" --credssp
	samba-tool gpo listall | grep NewGPO
	ucs-winrm rename-computer --name mycom --domainmode --credssp --client "$WIN1"
	# AD Benutzer&Computer: Neuen Benutzer anlegen.
	# Client-Anmeldung als neuer Benutzer: GPO Auswertung OK?
	ucs-winrm create-user --user-name "new1" --directory-entry --client "$WIN1" --credssp --user-password "Univention@99"
	ucs-winrm check-applied-gpos --client "$WIN1" --username 'new1' --userpwd "Univention@99" \
		--usergpo 'TestGPOUser' --usergpo 'Default Domain Policy' --usergpo 'NewGPO' \
		--computergpo 'TestGPOMachine' --computergpo 'Default Domain Policy'

	# Login an UMC als weiteres Mitglied der AD-Gruppe "Domain Admins" / "Domänen Administratoren".
	check_admin_umc benutzer1 "Univention@99"
	check_admin_umc benutzer2 "Univention@99"

	# Anlegen eines neuen Benutzers per UMC, Anmeldung mit dem neuen Benutzer am Windows Client
	udm users/user create --position "cn=users,dc=adtakeover,dc=test" --set username="newuser01" --set firstname="Random" --set lastname="User" --set password="Univention.99"
	ucs-winrm check-applied-gpos --client "$WIN1" --username 'newuser01' --userpwd "Univention.99" \
		--usergpo 'TestGPOUser' --usergpo 'Default Domain Policy' --usergpo 'NewGPO' \
		--computergpo 'TestGPOMachine' --computergpo 'Default Domain Policy'

	# Joinen eines weiteren Windows Clients in die (UCS-)Domäne
	ucs-winrm domain-join --dnsserver "$UCS" --client "$WIN2" --user "$WIN2_ADMIN" --password "$WIN2_PASSWORD" --domainpassword "$AD_PASSWORD" --domainuser "$AD_ADMIN"
	# Anmeldung als übernommener Benutzer, GPO's?
	ucs-winrm check-applied-gpos --client "$WIN2" --username 'benutzer13' --userpwd "Univention@99" \
		--usergpo 'TestGPOUser' --usergpo 'Default Domain Policy' --usergpo 'NewGPO' \
		--computergpo 'TestGPOMachine' --computergpo 'Default Domain Policy'

	echo "Success"
}

#  done:  Der AD Takeover sollte mit Windows Server 2003 R2 und Windows Server 2008R2 getestet werden
#    Folgende Testumgebung wird jeweils benötigt:
#  done:      UCS-Domäne bestehend aus DC Master, und einem weiteren DC
#  done:      AD-Domäne im gleichen IPv4-Netz mit identischem Domännennamen, bestehend aus mindestens einem AD-DC und einem gejointen Windows 7 Client
#  done:  Hostnamen und IP-Adressen sollten domänenübergreifend einzigartig gewählt sein. done
#  done:  Beide Domänen sollten sich DNS-technisch zunächst nicht "sehen", d.h. im AD z.B. sollte nicht das UCS-DNS eingetragen sein.
#  done:  Im AD sollten 1500 Benutzern und 40 Gruppen angelegt werden. Die Benutzer sollten auf die Gruppen verteilt werden.
#  done:  Ein Benutzer sollte zusätzlich in die Gruppe "Domain Admins" / "Domänen Administratoren" aufgenommen werden.
#  done:  Im AD sollten jeweils eine GPO, mit Benutzer bzw. Windows-Client verknüpft werden, z.B.: done
#  done:      Benutzerkonfiguration -> Administrative Vorlagen -> Startmenü und Taskleiste -> Lautstärkesymbol entfernen -> aktivieren/Ok
#        Computerkonfiguration -> Administrative Vorlagen -> System/Anmelden -> Diese Programme bei der Benutzeranmeldung ausführen -> Auszuführende Elemente -> notepad -> aktivieren/Ok
#    Zusätzlich sollte etwas erkennbar an der AD Default-Domänen-Policy geändert werden, z.B. done
#  done:      Benutzerkonfiguration -> Administrative Vorlagen -> "Liste "Alle Programme" aus dem Menü Start entfernen"
prepare_ad_takeover () {
	set -x
	set -e

	# shellcheck source=utils.sh
	. product-tests/samba/utils.sh
	eval "$(ucr shell ldap/base)"

	# Im AD sollten 1500 Benutzern und 40 Gruppen angelegt werden. Die Benutzer sollten auf die Gruppen verteilt werden.
	# in Benutzer sollte zusätzlich in die Gruppe "Domain Admins" / "Domänen Administratoren" aufgenommen werden.
	# Ein Benutzer sollte zusätzlich in die Gruppe "Domain Admins" / "Domänen Administratoren" aufgenommen werden.
	ucs-winrm create-multiple-user --user-prefix benutzer --user-amount 1500 --user-password "Univention@99"
	ucs-winrm create-multiple-adgroup --group-prefix gruppe --group-amount 40 --path "$ldap_base"
	ucs-winrm add-modulo-user-in-group
	ucs-winrm create-ou --name TestContainer --path "$ldap_base"
	ucs-winrm add-user-to-domainadmin --username benutzer1
	ucs-winrm add-user-to-domainadmin --username benutzer2

	# ein client vor dem takeover
	ucs-winrm domain-join \
		--dnsserver "$AD" \
		--client "$WIN1" \
		--user "$WIN1_ADMIN" \
		--password "$WIN1_PASSWORD" \
		--domainpassword "$AD_PASSWORD" \
		--domainuser "$AD_ADMIN"

	# Im AD sollten jeweils eine GPO, mit Benutzer bzw. Windows-Client verknüpft werden
	ucs-winrm create-gpo --name TestGPOUser --comment "testing new GPO in domain"
	ucs-winrm run-ps --cmd \
		'set-GPPrefRegistryValue -Name TestGPOUser -Context User -key "HKCU\Environment" -ValueName TestGPOUser -Type String -value TestGPOUser -Action Update'
	ucs-winrm link-gpo --name TestGPOUser --target "$ldap_base"

	ucs-winrm create-gpo --name TestGPOMachine --comment "testing new GPO in domain"
	ucs-winrm run-ps --cmd \
		'set-GPPrefRegistryValue -Name TestGPOMachine -Context Computer -key "HKLM\Environment" -ValueName TestGPOMachine -Type String -value TestGPOMachine -Action Update'
	ucs-winrm link-gpo --name TestGPOMachine --target "$ldap_base"

	# Zusätzlich sollte etwas erkennbar an der AD Default-Domänen-Policy geändert werden
	ucs-winrm run-ps --cmd \
		'set-GPPrefRegistryValue -Name "Default Domain Policy" -Context User -key "HKCU\Environment" -ValueName DefaultUserGPO -Type String -value TestGPOUser -Action Update'
	ucs-winrm run-ps --cmd \
		'set-GPPrefRegistryValue -Name "Default Domain Policy" -Context Computer -key "HKLM\Environment" -ValueName DefaultMachineGPO -Type String -value TestMachineUser -Action Update'

	echo "Success"
}
