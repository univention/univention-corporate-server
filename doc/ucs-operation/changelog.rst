.. SPDX-FileCopyrightText: 2021 - 2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _changelog:

******************
Document changelog
******************

This section shows the history of updates to the *Nubus for UCS - Operation Manual*.
The document was published on 28. March 2026 as work in progress document.

Year 2026
=========

.. list-table::
   :header-rows: 1
   :widths: 2 3 7

   * - Date
     - Chapter or topic
     - Change

   * - 22. Dec 2026
     - :ref:`system-administration-shares-quota`
     - Add section about file system quota.

   * - 21. Dec 2026
     - :ref:`system-administration-shares-access-rights`
     - Add section about access rights in file shares.

   * - 18. Dec 2026
     - :ref:`system-administration-shares-msdfs`
     - Add section about support for Microsoft Distributed File System (MSDFS).

   * - 04. Dec 2026
     - :ref:`system-administration-mail-server`
     - Add section about the configuration of the mail server.

   * - 02. Dec 2026
     - :ref:`system-administration-mail-ox-connector`
     - Add reference to *OX Connector* app.

   * - 02. Dec 2026
     - :ref:`system-administration-mail-client`
     - Add section about mail client configuration to access emails on the email server.

   * - 02. Dec 2026
     - :ref:`system-administration-mail-retrieval`
     - Add section about email retrieval from external mailboxes.

   * - 01. Dec 2026
     - :ref:`system-administration-mail-dnsbl`
     - Add section about DNS-based block lists for spam identification.

   * - 01. Dec 2026
     - :ref:`system-administration-mail-malware`
     - Add section about virus and malware detection.

   * - 30. Nov 2026
     - :ref:`system-administration-mail-spam`
     - Add section about spam detection and filtering.

   * - 27. Nov 2026
     - :ref:`system-administration-mail-quota`
     - Add section about mail quota.

   * - 26. Nov 2026
     - :ref:`system-administration-mail-install`
     - Add section about installation of the mail server.

   * - 13. Nov 2026
     - :ref:`references-ucr-variables`
     - Add :envvar:`domainname` and :envvar:`hostname` to the UCR variable reference.

   * - 05. Nov 2026
     - :ref:`domain-infrastructure-dns`
     - Add section about DNS.

   * - 04. Nov 2026
     - :ref:`domain-infrastructure-dhcp`
     - Add section about DHCP.

   * - 03. Nov 2026
     - :ref:`system-administration-web-proxy`
     - Add section about web proxy service.

   * - 30. Oct 2026
     - :ref:`domain-infrastructure-provisioning-service`
     - Add section about *Provisioning Service*.

   * - 19. Oct 2026
     - :ref:`management-interface-recycle-bin`
     - Add section about *Recycle Bin*.

   * - 16. Oct 2026
     - :ref:`system-administration-network-firewall`
     - Add section about packet filter firewall.

   * - 14. Oct 2026
     - :ref:`system-administration-nfs-share`
     - Add section about mounting a NFS share on a computer.

   * - 14. Oct 2026
     - :ref:`domain-infrastructure-udm-blocklists`
     - Add section about *Blocklists* management module and how to use LDAP ACLs for it.

   * - 13. Oct 2026
     - :ref:`lifecycle`
     - Clarify update scope in the lifecycle chapter.

   * - 12. Oct 2026
     - :ref:`management-interface-usage-statistics`
     - Add section about usage statistics in the *Management UI*.

   * - 28. Sep 2026
     - :ref:`system-administration-rate-limiting`
     - Add section for rate limiting approaches for HTTP services.

   * - 16. Sep 2026
     - :ref:`security-hardening-kerberos`
     - Add section about hardening password attributes and Kerberos keys.

   * - 14. Sep 2026
     - Document
     - Replace external UCS Manual references with internal links.

   * - 25. Aug 2026
     - :ref:`references-ucr-variables`
     - Add :envvar:`ldap/limits` reference documentation.

   * - 3. Aug 2026
     - :ref:`iam-authorization-engine`
     - Add section about the authorization engine,
       covering installation, configuration, policy management, and diagnosis.

   * - 22. Jul 2026
     - :envvar:`backup/clean/min_backups`
     - Add missing documentation for the UCR variable.

   * - 22. Jul 2026
     - :ref:`end-user-self-service`
     - Adjust default value documentation for some UCR variables.

   * - 21. Jul 2026
     - :ref:`domain-infrastructure-system-roles-backup-directory-node`
     - Fix naming issue for the Backup Directory node system role.

   * - 15. Jun 2026
     - :ref:`monitoring`
     - Add section about monitoring of Nubus for UCS systems and their services.

   * - 5. Jun 2026
     - :ref:`domain-infrastructure-ldap-directory`
     - Add section about the LDAP directory service.

   * - 3. Jun 2026
     - :ref:`management-interface-udm-command`
     - Add section about the :program:`udm` command-line interface.

   * - 29. May 2026
     - :ref:`system-administration-cron`
     - Add section about recurring actions with cron.

   * - 28. May 2026
     - :ref:`system-administration-system-services`
     - Add section about service management.

   * - 28. May 2026
     - :ref:`system-administration-regional-settings`
     - Add section about regional settings.

   * - 27. May 2026
     - :ref:`system-administration-logging`
     - Add section about log files and log rotation.

   * - 27. May 2026
     - :ref:`system-administration-diagnostics`
     - Add section about system diagnostics.

   * - 26. May 2026
     - :ref:`system-administration-access-authentication`
     - Add section about administrative access and authentication.

   * - 18. May 2026
     - :ref:`system-administration-ucr`
     - Add section about local system configuration with Univention Configuration Registry.

   * - 11. May 2026
     - :ref:`references-ucr-variables`
     - Add referenced but undefined UCR variables to the reference list.

   * - 11. May 2026
     - :ref:`listener-notifier`
     - Add section about Univention Listener and Notifier mechanism for domain replication.

   * - 07. May 2026
     - :ref:`iam-user-lockout`
     - Add section about user account lockout after failed sign-in attempts.

   * - 06. May 2026
     - :ref:`iam-user-activation-apps`
     - Add section about user activation for apps.

   * - 05. May 2026
     - :ref:`iam-last-bind`
     - Add section about the user's last sign-in time.

   * - 04. May 2026
     - :ref:`infrastructure-monitoring-ucs-dashboard`
     - Add section about *UCS Dashboard*.

   * - 29. Apr 2026
     - :ref:`management-interface-cookie-consent`
     - Add section about the cookie consent banner.

   * - 29. Apr 2026
     - :ref:`lifecycle-lets-encrypt`
     - Add section to inform about *Let's Encrypt*.

   * - 28. Apr 2026
     - :ref:`domain-infrastructure-tls`
     - Add section about certificate management.

   * - 24. Apr 2026
     - :ref:`management-interface-hardware-information`
     - Add section about the *Hardware information* management module.

   * - 23. Apr 2026
     - :ref:`management-interface-delegated-administration`
     - Add section about delegated administration.

   * - 23. Apr 2026
     - :ref:`management-interface-directory-reports`
     - Add section about directory reports.

   * - 22. Apr 2026
     - :ref:`domain-activity-logging`
     - Add section about logging of domain activity.

   * - 21. Apr 2026
     - :ref:`password-management-hashes`
     - Add section about password hashes.

   * - 20. Apr 2026
     - :ref:`domain-infrastructure-kerberos`
     - Add section about Kerberos in Nubus for UCS.

   * - 17. Apr 2026
     - :ref:`iam-http-api`
     - Add cross-reference to *UDM HTTP REST API*.

   * - 16. Apr 2026
     - :ref:`domain-infrastructure-join`
     - Add section about domain join.

   * - 19. Mar 2026
     - Document
     - Add missing chapter introductions and align them to the same pattern.

   * - 19. Mar 2026
     - :ref:`deployment-installation-secure-boot`
     - Add section about secure boot in UCS.

   * - 17. Mar 2026
     - :ref:`doc-entry`
     - Add introduction for the Nubus for UCS Operation Manual.

   * - 13. Mar 2026
     - :ref:`system-administration-network`
     - Add section about network configuration through the *Network settings* management module.

   * - 26. Feb 2026
     - :ref:`lifecycle-software-monitor`
     - Add section about *Software Monitor* management module.

   * - 25. Feb 2026
     - :ref:`lifecycle-package-maintenance-policy`
     - Add section about package maintenance policy.

   * - 24. Feb 2026
     - :ref:`system-administration-proxy`
     - Add section about proxy and its configuration.

   * - 23. Feb 2026
     - :ref:`system-administration-boot-manager`
     - Add section about the boot manager.

   * - 20. Feb 2026
     - :ref:`system-administration-kernel`
     - Add concept around Linux kernel.

   * - 19. Feb 2026
     - :ref:`iam-user-create-wizard`
     - Add configuration options for *User Create Wizard*.

   * - 18. Feb 2026
     - :ref:`management-interface-license`
     - Add how to activate the UCS license.

   * - 17. Feb 2026
     - :ref:`management-interface-theming`
     - Add section about how to customize the theme of the *Management UI*.

   * - 10. Feb 2026
     - :ref:`lifecycle-app-center`
     - Add section about Univention App Center

   * - 09. Feb 2026
     - :ref:`lifecycle-package-installation-management`
     - Add section about package installation and package management.

   * - 05. Feb 2026
     - :ref:`lifecycle-local-repository-servers`
     - Add section about local repository servers.

   * - 27. Jan 2026
     - :ref:`lifecycle-update-strategies`
     - Add section about update strategies for Nubus for UCS.

   * - 26. Jan 2026
     - :ref:`lifecycle-perform-updates`
     - Add section about how to make updates for Nubus for UCS.
   * - 26. Jan 2026
     - :ref:`lifecycle-versioning`
     - Add section about versioning of Nubus for UCS.

   * - 22. Jan 2026
     - :ref:`deployment-primary-dn-resilience-fault-tolerant-setup`
     - Add section about fault-tolerant domain setup.

   * - 20. Jan 2026
     - :ref:`deployment-primary-dn-resilience-backup-primary-promotion`
     - Add section about promotion to :term:`Primary Directory Node`.

   * - 20. Jan 2026
     - :ref:`domain-infrastructure-system-roles`
     - Add section about system roles in Nubus for UCS.

   * - 16. Jan 2026
     - :ref:`deployment`
     - Add section about installation of Nubus for UCS.

   * - 13. Jan 2026
     - Document
     - Add German translation for existing content.

   * - 06. Jan 2026
     - :ref:`references-ucr-variables`
     - Add reference section for :term:`UCR variables <UCR variable>`.

   * - 06. Jan 2026
     - :ref:`ucs-operation-groups`
     - Add section about user group management.

Year 2025
=========

.. list-table::
   :header-rows: 1
   :widths: 2 3 7

   * - Date
     - Chapter or topic
     - Change

   * - 19. Dec 2025
     - :ref:`password-management`
     - Restructure password management section.

   * - 18. Dec 2025
     - :ref:`password-management-windows-client`
     - Add section about Samba domain password policy.

   * - 09. Dec 2025
     - :ref:`password-management-policies`
     - Add section about password policies.

   * - 03. Dec 2025
     - :ref:`end-user-self-service`
     - Add section about *End User Self Service*.

   * - 02. Dec 2025
     - :ref:`management-interface-auth`
     - Add section about authentication to Nubus for UCS.

   * - 16. Sep 2025
     - Document
     - Create document and build structure.
