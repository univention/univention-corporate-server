.. SPDX-FileCopyrightText: 2021-2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _references-ucr-variables:

**********************
UCR variable reference
**********************

This section provides a reference for UCR variables.

.. envvar:: auth/faillog

   Controls whether Nubus for UCS automatically locks user accounts
   after too many failed sign-in attempts.
   When set to ``yes``,
   the lockout mechanism is active.
   When unset,
   the lockout mechanism is inactive.

   Configure the number of failed attempts that trigger the lockout
   in :envvar:`auth/faillog/limit`.

   For information about configuring the PAM stack lockout,
   see :ref:`iam-user-lockout-pam`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: auth/faillog/limit

   Sets the number of failed sign-in attempts
   that trigger an automatic account lockout.
   This variable has effect only
   when :envvar:`auth/faillog` is set to ``yes``.

   For information about configuring the PAM stack lockout,
   see :ref:`iam-user-lockout-pam`.

   :Default value: ``5``
   :Type: integer


.. envvar:: auth/faillog/lock_global

   Controls whether Nubus for UCS stores account lockouts
   globally in the LDAP directory
   instead of locally on each system.
   When set to ``yes``,
   a lockout on one system applies to all systems in the domain.
   When unset,
   lockouts apply only to the local system.

   You can set this variable only on
   :term:`Primary Directory Node` or :term:`Backup Directory Node` systems,
   because other system roles lack write permissions in the LDAP directory.

   For information about configuring the PAM stack lockout,
   see :ref:`iam-user-lockout-pam`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: auth/faillog/root

   Controls whether the automatic account lockout
   also applies to the ``root`` user account.
   By default,
   Nubus for UCS exempts ``root`` from the lockout mechanism.
   When set to ``yes``,
   the lockout applies to ``root`` as well.

   For information about configuring the PAM stack lockout,
   see :ref:`iam-user-lockout-pam`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: auth/faillog/unlock_time

   Sets the time in seconds
   after which Nubus for UCS automatically unlocks a locked account.
   When unset,
   the lockout has no time limit
   and an administrator must unlock the account manually.
   When set to ``0``,
   Nubus for UCS resets the lockout counter immediately.

   For information about configuring the PAM stack lockout,
   see :ref:`iam-user-lockout-pam`.

   :Default value: not set
   :Possible values: integer (seconds), ``0`` for immediate counter reset, not set
   :Type: integer

.. envvar:: backup/clean/max_age

   Specifies the maximum age in days of backup files in
   :file:`/var/univention-backup/`.
   If this variable is unset,
   the system doesn't delete old backup files automatically.
   If fewer than the minimum number of backup files exists,
   the cleanup doesn't delete files even when they exceed the configured age.

   For the minimum number of retained backup files,
   see :envvar:`backup/clean/min_backups`.

   :Default value: not set
   :Type: integer


.. envvar:: backup/clean/min_backups

   Specifies the minimum number of backup files to retain in
   :file:`/var/univention-backup/`
   when the automatic cleanup deletes old backup files.

   This variable only takes effect together with
   :envvar:`backup/clean/max_age`.
   If fewer backup files than the configured minimum exist,
   the cleanup doesn't delete files automatically,
   even when they exceed the configured maximum age.

   For information about configuring the maximum file age,
   see :envvar:`backup/clean/max_age`.

   :Default value: ``10``
   :Type: unsigned integer


.. envvar:: cups/server

   Specifies the CUPS print server
   to which this system forwards print jobs.
   A *Print server* policy can override this value.

   For information about configuring the print server,
   see :ref:`system-administration-print-server`.

   :Default value: not set; ``localhost`` on print server installations
   :Type: string



.. envvar:: directory/manager/blocklist/cleanup/cron

   Specifies when the cleanup script runs
   to lift expired block list entries.
   The script removes entries whose retention time has elapsed.
   Use standard cron schedule syntax.
   For the syntax, run :command:`man 5 crontab`.

   For the block list feature this variable depends on,
   see :envvar:`directory/manager/blocklist/enabled`.

   For general information about the *Blocklists* management module,
   see :external+uv-nubus-manual:ref:`nubus-domain-blocklists`
   in :cite:t:`uv-nubus-manual`.

   :Default value: ``0 8 * * *``
   :Type: cron


.. envvar:: directory/manager/blocklist/enabled

   Controls whether Nubus for UCS automatically blocks property values
   removed from a UDM object,
   preventing them from being reused on other objects.
   When set to ``false``,
   the block list feature is inactive.

   Configure the cleanup schedule with
   :envvar:`directory/manager/blocklist/cleanup/cron`.

   For general information about the *Blocklists* management module,
   see :external+uv-nubus-manual:ref:`nubus-domain-blocklists`
   in :cite:t:`uv-nubus-manual`.

   :Default value: ``false``
   :Possible values: ``true``, ``false``
   :Type: boolean


.. envvar:: directory/manager/mail-address/uniqueness

   Controls whether alternative email addresses must also be globally unique.
   When unset,
   only the primary email address must be unique across the domain.
   When set to ``true``,
   alternative email addresses must also be unique
   and can't overlap with any primary email address.

   :Default value: ``false``
   :Possible values: ``true``, ``false``
   :Type: boolean


.. envvar:: directory/manager/templates/alphanum/whitelist

   Specifies additional characters to preserve
   when the UDM object template option ``<:alphanum>`` is applied.
   By default,
   ``<:alphanum>`` removes all characters that aren't letters or digits.
   Characters listed in this variable are exempt from removal.

   :Default value: not set
   :Type: string


.. envvar:: directory/manager/user_group/uniqueness

   If activated with the value ``true``
   or the variable isn't set,
   usernames and group names must be distinct.
   That means if there is a username ``test``,
   then Nubus doesn't allow a group with the name ``test``.

   For information where to this variable applies,
   see :ref:`ucs-operation-groups-management-tab-general-name`
   in :ref:`ucs-operation-groups-creation-assignment`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean

.. envvar:: directory/manager/web/modules/groups/group/checks/circular_dependency

   If activated with the value ``yes``
   or the variable isn't set,
   Nubus automatically detects cyclic dependencies of nested groups
   and refuses to create them.
   To deactivate the check,
   set it to the value ``no``.

   For information about where this variable applies,
   see :ref:`ucs-operation-groups-management-nested`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean

.. envvar:: directory/manager/web/modules/users/user/properties/mailPrimaryAddress/required

   If activated with the value ``true``,
   the *User creation wizard* requires functional administrators
   to provide a primary email address when creating user accounts.

   For information about this requirement,
   see :ref:`iam-user-create-wizard-require-primary-email`.

   :Default value: not set
   :Possible values: ``true``, ``false``, not set
   :Type: boolean

.. envvar:: directory/manager/web/modules/users/user/wizard/disabled

   Controls whether the *User creation wizard*
   appears in the *Users* management module
   in the *Management UI*.
   When set to ``true``,
   Nubus deactivates the user creation wizard
   and displays the full user creation form instead.
   When unset or set to ``false``,
   the wizard appears.

   For information about using the user creation wizard,
   see :ref:`iam-user-create-wizard`.

   :Default value: not set
   :Possible values: ``true``, ``false``, not set
   :Type: boolean

.. envvar:: directory/manager/web/modules/users/user/wizard/property/disabled/default

   Sets the default value for the *Account disabled* checkbox
   in the *User creation wizard*.
   When set to ``true``,
   the wizard creates deactivated user accounts.
   When set to ``false``,
   the wizard creates activated user accounts.

   For information about this property,
   see :ref:`iam-user-create-wizard-account-properties`.

   :Default value: not set
   :Possible values: ``true``, ``false``, not set
   :Type: boolean

.. envvar:: directory/manager/web/modules/users/user/wizard/property/disabled/visible

   Controls whether the *Account disabled* checkbox
   appears in the *User creation wizard*.
   When set to ``true``,
   functional administrators can see the checkbox.
   When unset or set to ``false``,
   the checkbox doesn't appear.

   For information about this property,
   see :ref:`iam-user-create-wizard-account-properties`.

   :Default value: not set
   :Possible values: ``true``, ``false``, not set
   :Type: boolean

.. envvar:: directory/manager/web/modules/users/user/wizard/property/invite/default

   Sets the default value for the *Invite user via e-mail* checkbox
   in the *User creation wizard*.
   When set to ``true``,
   the checkbox is enabled by default for new user creation.
   When set to ``false``,
   the checkbox is disabled by default.

   For information about this property,
   see :ref:`iam-user-create-wizard-account-properties`.

   :Default value: not set
   :Possible values: ``true``, ``false``, not set
   :Type: boolean

.. envvar:: directory/manager/web/modules/users/user/wizard/property/invite/visible

   Controls whether the *Invite user via e-mail* checkbox
   appears in the *User creation wizard*.
   When set to ``true``,
   functional administrators can see the checkbox.
   When unset or set to ``false``,
   the checkbox doesn't appear.

   For information about this property,
   see :ref:`iam-user-create-wizard-account-properties`.

   :Default value: not set
   :Possible values: ``true``, ``false``, not set
   :Type: boolean

.. envvar:: directory/manager/web/modules/users/user/wizard/property/overridePWLength/default

   Sets the default value for the *Override password check* checkbox
   in the *User creation wizard*.
   When set to ``true``,
   the password quality and minimum length checks are bypassed by default.
   When set to ``false``,
   password checks are applied by default.

   For information about this property,
   see :ref:`iam-user-create-wizard-account-properties`.

   :Default value: not set
   :Possible values: ``true``, ``false``, not set
   :Type: boolean

.. envvar:: directory/manager/web/modules/users/user/wizard/property/overridePWLength/visible

   Controls whether the *Override password check* checkbox
   appears in the *User creation wizard*.
   When set to ``true``,
   functional administrators can see the checkbox.
   When unset or set to ``false``,
   the checkbox doesn't appear.

   For information about this property,
   see :ref:`iam-user-create-wizard-account-properties`.

   :Default value: not set
   :Possible values: ``true``, ``false``, not set
   :Type: boolean

.. envvar:: directory/manager/web/modules/users/user/wizard/property/pwdChangeNextLogin/default

   Sets the default value for the *User has to change password on next login* checkbox
   in the *User creation wizard*.
   When set to ``true``,
   users must change their password on the next sign-in by default.
   When set to ``false``,
   this requirement is not set by default.

   For information about this property,
   see :ref:`iam-user-create-wizard-account-properties`.

   :Default value: not set
   :Possible values: ``true``, ``false``, not set
   :Type: boolean

.. envvar:: directory/manager/web/modules/users/user/wizard/property/pwdChangeNextLogin/visible

   Controls whether the *User has to change password on next login* checkbox
   appears in the *User creation wizard*.
   When set to ``true``,
   functional administrators can see the checkbox.
   When unset or set to ``false``,
   the checkbox doesn't appear.

   For information about this property,
   see :ref:`iam-user-create-wizard-account-properties`.

   :Default value: not set
   :Possible values: ``true``, ``false``, not set
   :Type: boolean

.. envvar:: directory/reports/cleanup/age

   Specifies the maximum age of a report file in seconds
   before the cleanup cron job removes it.
   If the variable is unset,
   the system uses a default of ``43200`` seconds (12 hours).

   For information about configuring report cleanup,
   see :ref:`management-interface-directory-reports-create-umc`.

   :Default value: ``43200``
   :Type: integer


.. envvar:: directory/reports/cleanup/cron

   Specifies when the cron job runs to remove expired report files.
   Use standard cron schedule syntax.
   For the syntax, run :command:`man 5 crontab`.
   The cleanup job removes reports that exceed the age
   configured in :envvar:`directory/reports/cleanup/age`.

   For information about configuring report cleanup,
   see :ref:`management-interface-directory-reports-create-umc`.

   :Default value: ``0 0 * * *``
   :Type: cron


.. envvar:: directory/reports/logo

   Specifies the path to an image file
   to use as the logo in the header of PDF reports.
   You can use common image formats such as JPEG, PNG, and GIF.
   The system scales the image to a fixed width of 5.0 cm.

   For information about customizing report appearance,
   see :ref:`management-interface-directory-reports-customize`.

   :Default value: ``/usr/share/univention-directory-reports/univention_logo.png``
   :Type: string

.. envvar:: directory/reports/templates/csv/.*

   Registers a CSV report template for a specific object type.
   The variable name follows the pattern
   :samp:`directory/reports/templates/csv/{NAME}`,
   where :samp:`{NAME}` is an arbitrary identifier, for example ``user1``.

   The value consists of four space-separated fields:

   .. code-block:: none

      <module> "<report name>" <directory> <template file>

   ``<module>``
      The UDM module the report applies to,
      for example ``users/user``, ``groups/group``, or ``computers/computer``.

   ``"<report name>"``
      The display name shown in the management module.
      Enclose the name in double quotes.

   ``<directory>``
      The path to the directory containing the template file.

   ``<template file>``
      The CSV template filename relative to ``<directory>``.

   Example:

   .. code-block:: none

      users/user "CSV Report" /etc/univention/directory/reports/default users.csv

   For information about creating and registering report templates,
   see :ref:`management-interface-directory-reports-customize`.

   :Default value: not set
   :Type: string


.. envvar:: directory/reports/templates/pdf/.*

   Registers a PDF report template for a specific object type.
   The variable name follows the pattern
   :samp:`directory/reports/templates/pdf/{NAME}`,
   where :samp:`{NAME}` is an arbitrary identifier, for example ``user1``.

   The value consists of four space-separated fields:

   .. code-block:: none

      <module> "<report name>" <directory> <template file>

   ``<module>``
      The UDM module the report applies to,
      for example ``users/user``, ``groups/group``, or ``computers/computer``.

   ``"<report name>"``
      The display name shown in the management module.
      Enclose the name in double quotes.

   ``<directory>``
      The path to the directory containing the template file.
      The system resolves the actual template file from a language-specific subdirectory
      of ``<directory>``, for example :file:`de_DE/` or :file:`en_US/`.
      If no language subdirectory exists,
      it loads the template directly from ``<directory>``.

   ``<template file>``
      The template filename relative to the resolved directory.
      Use ``.rml`` files for RML-based PDF reports
      and ``.tex`` files for LaTeX-based PDF reports.

   Example:

   .. code-block:: none

      users/user "PDF Document" /etc/univention/directory/reports/default users.rml

   For information about creating and registering report templates,
   see :ref:`management-interface-directory-reports-customize`.

   :Default value: not set
   :Type: string

.. envvar:: dns/allow/transfer

   Controls which systems can request DNS zone transfers
   when you use the LDAP backend.
   Set the variable to ``any`` to allow transfers from all systems
   or to ``none`` to deny all transfers,
   including transfers to legitimate secondary servers.
   Alternatively, specify allowed IP addresses or networks,
   or reference an access control list defined in :file:`/etc/bind/local.conf`.
   Separate multiple entries with semicolons.

   For information about zone transfers,
   see :ref:`domain-infrastructure-dns-zone-transfer-configuration`.

   :Default value: ``any``
   :Type: list of strings

.. envvar:: dns/backend

   Selects the DNS data backend.
   The value ``ldap`` selects the UCS OpenLDAP directory,
   and ``samba4`` selects the Samba LDB database.
   On Directory Nodes running Samba 4,
   don't change the backend to ``ldap``.

   For information about the backends,
   see :ref:`domain-infrastructure-dns-data-backend-configuration`.

   :Default value: ``ldap``
   :Possible values: ``ldap``, ``samba4``
   :Type: string

.. envvar:: dns/debug/level

   Controls the level of detail in BIND debug output.
   A value of ``0`` deactivates debug output.
   Higher values provide more detail.
   Restart BIND after changing this variable.

   For information about BIND debug output,
   see :ref:`domain-infrastructure-dns-bind-debug`.

   :Default value: ``0``
   :Possible values: integers from ``0`` through ``11``
   :Type: integer

.. envvar:: dns/dlz/debug/level

   Controls the level of detail in debug output
   from the Samba DLZ interface used by BIND.
   A value of ``0`` deactivates debug output.
   Higher values provide more detail.
   Restart BIND after changing this variable.

   For information about BIND debug output,
   see :ref:`domain-infrastructure-dns-bind-debug`.

   :Default value: ``0``
   :Possible values: integers from ``0`` through ``11``
   :Type: integer

.. envvar:: dns/forwarder1

   You can configure external DNS servers to resolve hostnames and addresses
   outside the Nubus for UCS domain.
   The local domain DNS server automatically queries an external DNS server
   when it can't find an address in the local LDAP directory.
   This variable sets the first external DNS server.

   For information about configuring external DNS servers,
   see :ref:`system-administration-network-name-servers`.

   :Type: string


.. envvar:: dns/forwarder2

   This UCR variable sets the second external DNS server.
   For more details about the forwarder,
   see :envvar:`dns/forwarder1`.

   :Type: string


.. envvar:: dns/forwarder3

   This UCR variable sets the third external DNS server.
   For more details about the forwarder,
   see :envvar:`dns/forwarder1`.

   :Type: string


.. envvar:: domainname

   Contains the DNS domain name of the Nubus for UCS system,
   for example ``example.com``.
   The domain name doesn't have to match the external DNS domain name,
   for example the domain name used for a website.

   The system combines this value with the :envvar:`hostname`
   to form the fully qualified domain name,
   for example ``server.example.com``.
   The setup process also uses the value for domain-related settings,
   including LDAP and Kerberos settings.

   The setup process sets this variable during system setup or domain join.
   The variable is read-only in the UCR module of the management interface.

   :Default value: no fixed default; set during system setup or domain join
   :Type: string


.. envvar:: fetchmail/autostart

   Controls the start mode of the Fetchmail service.
   When set to ``no`` or ``disabled``,
   the service can't be started.
   When set to ``manually``,
   the service doesn't start automatically during system boot,
   but you can start it manually later.

   For information about fetching emails from external mailboxes,
   see :ref:`system-administration-mail-retrieval`.

   :Type: boolean


.. envvar:: gateway

   You need a gateway to send traffic to networks outside your local subnet.
   This variable sets the IPv4 address of the default gateway.
   A gateway you configure here takes priority over router advertisements.

   For information about configuring gateways,
   see :ref:`system-administration-network-gateway`.

   :Type: string


.. envvar:: grub/append

   Use this variable to pass additional options to the Linux kernel.
   For a complete list of available kernel parameters,
   see `Linux Kernel Parameters <https://www.kernel.org/doc/html/latest/admin-guide/kernel-parameters.html>`_.

   For more information about configuring the GRUB boot manager,
   see :ref:`system-administration-boot-manager-configuration`.

   :Default value: not set
   :Type: string


.. envvar:: grub/bootsplash

   Controls whether GRUB displays a graphical startup animation when your system boots.
   When set to ``splash``,
   GRUB displays the animation.
   When set to ``nosplash`` or unset,
   GRUB doesn't display an animation.

   For more information about configuring the GRUB boot manager,
   see :ref:`system-administration-boot-manager-configuration`.

   :Default value: not set
   :Possible values: ``splash``, ``nosplash``, not set
   :Type: string


.. envvar:: grub/gfxmode

   Specifies the graphical resolution for the boot menu.
   Use the format :samp:`{HORIZONTAL}x{VERTICAL}@{COLORDEPTHBIT}`,
   for example ``1024x768@16``.
   Your system's VESA BIOS supports only specific resolutions.

   For more information about available VESA modes,
   see `VESA BIOS Extensions <https://en.wikipedia.org/wiki/VESA_BIOS_Extensions>`_.

   For more information about configuring the GRUB boot manager,
   see :ref:`system-administration-boot-manager-configuration`.

   :Default value: ``800x600@16``
   :Type: string


.. envvar:: grub/timeout

   Specifies how long in seconds the boot menu waits for user input
   before GRUB boots the default kernel.
   When you set this to ``0``,
   GRUB boots the default kernel immediately.
   When you set this to ``-1``,
   you must select the kernel manually.

   For more information about configuring the GRUB boot manager,
   see :ref:`system-administration-boot-manager-configuration`.

   :Default value: ``5``
   :Possible values: integer, ``0`` for immediate boot, ``-1`` for manual selection
   :Type: integer

.. envvar:: guardian/cerbos/audit-logging/enabled

   Controls whether the authorization engine writes access
   and decision audit logs.
   When set to ``true``,
   the engine logs every request that it receives
   and every decision that it returns.
   The engine writes the logs to its standard output.

   Changing this variable regenerates its configuration file
   and restarts the authorization engine.
   Requests fail during the restart.

   The audit logs contain request payloads,
   which can include personal data.
   Activate audit logging only as long as you need it.

   For more information about the authorization engine,
   see :ref:`iam-authorization-engine-configure`.

   :Default value: ``false``
   :Possible values: ``true``, ``false``
   :Type: boolean


.. envvar:: guardian/cerbos/log-level

   Sets the log level for :program:`Cerbos`.

   Changing this variable regenerates its configuration file
   and restarts the authorization engine.
   Requests fail during the restart.

   The ``DEBUG`` value logs request payloads,
   which can include personal data.
   Use ``DEBUG`` only as long as you need it.

   For more information about the authorization engine,
   see :ref:`iam-authorization-engine-configure`.

   :Default value: ``WARN``
   :Possible values: ``DEBUG``, ``INFO``, ``WARN``, ``ERROR``
   :Type: string

.. envvar:: hostname

   Contains the name of the Nubus for UCS system without the DNS domain name,
   for example ``server``.

   The system combines this value with :envvar:`domainname`
   to form the fully qualified domain name,
   for example ``server.example.com``.
   The system also uses the hostname in configuration files,
   including :file:`/etc/hostname` and :file:`/etc/hosts`.

   The setup process sets this variable during system setup.
   The hostname can't be changed after the system has joined the domain.
   The variable is read-only in the UCR module of the management interface.

   :Default value: no fixed default
   :Type: string

.. envvar:: interfaces/*/address

   Configure the IPv4 address for a network interface.
   The variable name follows the pattern :samp:`interfaces/{INTERFACE}/address`,
   for example :samp:`interfaces/eth0/address`.
   If you want to use DHCP,
   don't set this variable.
   See :envvar:`interfaces/*/type` for dynamic assignment.

   For information about configuring IPv4 addresses,
   see :ref:`system-administration-network-ipv4`.

   :Type: string


.. envvar:: interfaces/*/ipv6/acceptRA

   Enable Stateless Address Autoconfiguration (SLAAC) for a network interface.
   When you activate this option,
   routers on the local network segment assign the IPv6 address.
   The variable name follows the pattern :samp:`interfaces/{INTERFACE}/ipv6/acceptRA`,
   for example :samp:`interfaces/eth0/ipv6/acceptRA`.

   For information about configuring IPv6 addresses,
   see :ref:`system-administration-network-ipv6`.

   :Type: boolean


.. envvar:: interfaces/*/ipv6/address

   Configure a static IPv6 address for a network interface.
   The variable name follows the pattern
   :samp:`interfaces/{INTERFACE}/ipv6/{IDENTIFIER}/address`,
   for example :samp:`interfaces/eth0/ipv6/default/address`.
   Use ``default`` for the primary address;
   you can use functional names like ``mail`` or ``web`` for additional addresses.
   If you want to use SLAAC,
   don't set this variable.
   See :envvar:`interfaces/*/ipv6/acceptRA` for automatic configuration.

   For information about configuring IPv6 addresses,
   see :ref:`system-administration-network-ipv6`.

   :Type: string


.. envvar:: interfaces/*/ipv6/prefix

   Configure the IPv6 prefix length in CIDR notation for a network interface.
   The variable name follows the pattern
   :samp:`interfaces/{INTERFACE}/ipv6/{IDENTIFIER}/prefix`,
   for example :samp:`interfaces/eth0/ipv6/default/prefix`.
   If you want to use SLAAC,
   don't set this variable.
   See :envvar:`interfaces/*/ipv6/acceptRA` for automatic configuration.

   For information about configuring IPv6 addresses,
   see :ref:`system-administration-network-ipv6`.

   :Type: string
   :Possible values: ``0`` to ``128``


.. envvar:: interfaces/*/netmask

   Configure the network mask for a network interface.
   The variable name follows the pattern :samp:`interfaces/{INTERFACE}/netmask`,
   for example :samp:`interfaces/eth0/netmask`.

   For information about configuring IPv4 addresses,
   see :ref:`system-administration-network-ipv4`.

   :Type: string


.. envvar:: interfaces/*/setting

   Configure arbitrary settings for a network interface.
   The variable name follows the pattern :samp:`interfaces/{INTERFACE}/{SETTING}`,
   where :samp:`{SETTING}` can be any of the supported interface configuration options.

   Common settings include:

   * :envvar:`interfaces/*/address` — IPv4 address
   * :envvar:`interfaces/*/netmask` — Network mask
   * :envvar:`interfaces/*/type` — Type of IP assignment
   * :envvar:`interfaces/*/ipv6/address` — IPv6 address
   * :envvar:`interfaces/*/ipv6/prefix` — IPv6 prefix length
   * :envvar:`interfaces/*/ipv6/acceptRA` — Enable SLAAC

   You can define virtual interfaces using the same pattern with a numeric suffix.
   For example,
   virtual interfaces use the naming convention ``eth0_1``, ``eth0_2``, and so on.
   In the network interface listing,
   these appear with colons instead of underscores,
   such as ``eth0:1`` and ``eth0:2``.
   This allows one network card to have multiple independent configurations and IP addresses.

   For information about configuring network interfaces,
   see :ref:`system-administration-network-ipv4` and :ref:`system-administration-network-ipv6`.

   :Type: depends on setting


.. envvar:: interfaces/*/type

   Define the type of IP assignment for a network interface.
   The variable name follows the pattern :samp:`interfaces/{INTERFACE}/type`,
   for example :samp:`interfaces/eth0/type`.

   Choose from the following values:

   ``static``
      Configure the interface with static values
      from additional variables like :envvar:`interfaces/*/address`.

   ``dhcp``
      Enable dynamic assignment over DHCP.

   ``manual``
      Require manual configuration.

   For information about configuring IPv4 addresses,
   see :ref:`system-administration-network-ipv4`.

   :Type: string
   :Possible values: ``static``, ``dhcp``, ``manual``


.. envvar:: ipv6/gateway

   You can configure an IPv6 gateway.
   For IPv6,
   you must enter a gateway in static configuration;
   for dynamic configuration,
   it's optional but recommended.
   A gateway you configure here takes priority over router advertisements,
   which might otherwise change the route.
   You can append a zone index with a percent sign (%)
   to specify the interface this address is reachable from.

   For information about configuring IPv6 gateways,
   see :ref:`system-administration-network-gateway`.

   :Type: string


.. envvar:: kerberos/adminserver

   Specify which system serves as the Kerberos admin server.
   The Kerberos admin server runs on the Primary Directory Node
   and manages the administrative settings of the domain.

   For information about configuring the Kerberos administration server,
   see :ref:`domain-infrastructure-kerberos-administration-server`.

   :Type: string

.. envvar:: kerberos/defaults/enctypes/permitted

   Specifies the Kerberos encryption types
   that the system permits during session-key negotiation.
   The system writes the value to :file:`/etc/krb5.conf`
   for Heimdal and MIT Kerberos clients.

   Enter Kerberos encryption type names separated by blanks.
   When unset,
   the system permits AES, RC4, DES, and Triple DES encryption types.

   For information about restricting the permitted encryption types,
   see :ref:`security-hardening-kerberos-restrict-encryption-types`.

   :Default value: ``aes256-cts-hmac-sha1-96 aes128-cts-hmac-sha1-96 arcfour-hmac-md5 des-cbc-crc des-cbc-md5 des-cbc-md4 des3-hmac-sha1 des3-cbc-sha1``
   :Type: string

.. envvar:: kerberos/defaults/dns_lookup_kdc

   Control whether the system queries DNS service records for Kerberos KDC servers.
   When you set this variable to ``true`` or leave it unset,
   the system reads the KDC(s) from DNS service records.
   Set it to ``false`` to disable DNS lookup,
   in which case you must configure the KDC(s) through the :envvar:`kerberos/kdc` variable.

   For information about configuring the Kerberos KDC,
   see :ref:`domain-infrastructure-kerberos-kdc`.

   :Default value: not set, equivalent to ``true``
   :Possible values: ``true``, ``false``, not set
   :Type: string


.. envvar:: kerberos/kdc

   Specify a list of Kerberos KDC servers.
   Use fully qualified domain names (FQDN) for the hostnames
   and separate multiple values with a blank.
   If you don't set this variable,
   the system queries DNS service records for the KDC,
   see :envvar:`kerberos/defaults/dns_lookup_kdc`.

   For information about overriding the KDC for a specific system,
   see :ref:`domain-infrastructure-kerberos-kdc`.

   :Type: string


.. envvar:: kerberos/realm

   Contains the name of the Kerberos realm,
   which is the common Kerberos trust context of a domain.
   The installer sets this value during the installation of the Primary Directory Node,
   and you cannot change it afterward.

   For information about configuring the Kerberos realm,
   see :ref:`domain-infrastructure-kerberos-realm`.

   :Type: string


.. envvar:: kernel/blacklist

   Use this variable to prevent specific kernel modules from loading automatically.
   The system automatically detects and loads required drivers (kernel modules).
   You can use this variable to exclude modules that you don't want the system to load.
   If you need to blacklist multiple modules,
   separate them with a semicolon.

   For information about kernel module configuration,
   see :ref:`system-administration-kernel-modules-detection`.

   :Default value: not set
   :Possible values: semicolon-separated list of module names
   :Type: list


.. envvar:: kernel/modules

   Use this variable to load kernel modules that the system doesn't automatically detect.
   The system automatically detects and loads required drivers (kernel modules).
   You can use this variable to load modules that the system can't automatically detect.
   If you need to load multiple modules,
   separate them with a semicolon.

   For information about kernel module configuration,
   see :ref:`system-administration-kernel-modules-detection`.

   :Default value: not set
   :Possible values: semicolon-separated list of module names
   :Type: list

.. envvar:: ldap/acl/nestedgroups

   Controls whether nested groups are evaluated
   during LDAP ACL processing.
   If this variable is unset,
   nested groups are evaluated.

   :Default value: not set, equivalent to enabled
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean

.. envvar:: ldap/acl/read/anonymous

   Controls whether the LDAP server allows anonymous access
   to the LDAP directory without authentication.
   If this variable is unset,
   anonymous access is denied.

   :Default value: ``no``
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean

.. envvar:: ldap/acl/read/ips

   Specifies IP addresses that may use anonymous read access
   even when authenticated LDAP searches are required.
   Separate multiple values with commas.

   Example:

   .. code-block:: none

      127.0.0.1,192.168.0.0%255.255.255.0

   For the general anonymous access setting,
   see :envvar:`ldap/acl/read/anonymous`.

   :Default value: not set
   :Type: list

.. envvar:: ldap/database/internal/acl/blocklists/groups/read

   Specifies the LDAP distinguished names (DNs) of groups
   whose members may read entries below ``cn=blocklists,cn=internal``.
   Separate multiple group DNs with a pipe character (``|``).

   When this variable is unset,
   everybody can read block list entries.
   When you set this variable,
   only members of the configured groups retain read access.

   This variable applies on :term:`Primary Directory Node`
   and :term:`Backup Directory Node` systems.

   For information about how to apply the LDAP ACLs,
   see :ref:`domain-infrastructure-udm-blocklists`.
   For general information about the *Blocklists* management module,
   see :external+uv-nubus-manual:ref:`nubus-domain-blocklists`
   in :cite:t:`uv-nubus-manual`.

   :Default value: not set
   :Type: list

.. envvar:: ldap/database/internal/acl/blocklists/groups/write

   Specifies the LDAP distinguished names (DNs) of groups
   whose members may write entries below ``cn=blocklists,cn=internal``.
   Separate multiple group DNs with a pipe character (``|``).

   Members of configured groups can modify block list entries,
   but don't receive write access to other entries below ``cn=internal``.
   On :term:`Primary Directory Node` systems,
   this access supplements the default write access
   for UCS nodes and members of the ``Domain Admins`` group.

   This variable applies only on :term:`Primary Directory Node` systems.

   For information about how to apply the LDAP ACLs,
   see :ref:`domain-infrastructure-udm-blocklists`.
   For general information about the *Blocklists* management module,
   see :external+uv-nubus-manual:ref:`nubus-domain-blocklists`
   in :cite:t:`uv-nubus-manual`.

   :Default value: not set
   :Type: list

.. envvar:: ldap/database/internal/overlay/dds/max-ttl

   Sets the maximum time-to-live (TTL) in seconds
   for dynamic objects in the internal LDAP database.
   Dynamic objects can't persist longer than this value.

   The :program:`OpenLDAP` Dynamic Directory Services (DDS) overlay
   uses this setting on the :term:`Primary Directory Node`.
   The setting also limits the retention time
   for *Recycle Bin* entries.

   :Default value: ``31536000`` (365 days)
   :Type: positive integer

.. envvar:: ldap/database/internal/overlay/dds/min-ttl

   Sets the minimum time-to-live (TTL) in seconds
   for dynamic objects in the internal LDAP database.
   Dynamic objects must persist for at least this duration.

   The :program:`OpenLDAP` Dynamic Directory Services (DDS) overlay
   uses this setting on the :term:`Primary Directory Node`.
   The setting also limits the retention time
   for *Recycle Bin* entries.

   :Default value: ``86400`` (1 day)
   :Type: positive integer

.. envvar:: ldap/acl/user/passwordreset/accesslist/groups/dn

   Specifies the distinguished name (DN) of a group
   whose members may reset other users' passwords.
   This variable is one concrete instance of the variable family
   :samp:`ldap/acl/user/passwordreset/accesslist/groups/{IDENTIFIER}`.

   The package sets this variable automatically during installation
   for the default ``User Password Admins`` group.

   :Default value: ``cn=User Password Admins,cn=groups,$ldap_base``
   :Type: string

.. envvar:: ldap/acl/user/passwordreset/attributes

   Specifies the LDAP attributes
   that password reset groups may modify.
   If this variable is unset,
   the standard password reset attribute set applies.

   :Default value: ``krb5Key,userPassword,sambaPwdCanChange,sambaPwdMustChange,sambaLMPassword,sambaNTPassword,sambaPwdLastSet,pwhistory,sambaPasswordHistory,krb5KDCFlags,krb5KeyVersionNumber,krb5PasswordEnd,shadowMax,shadowLastChange``
   :Type: list

.. envvar:: ldap/acl/user/passwordreset/protected/gid

   Specifies groups whose members are protected
   against password resets by password reset groups.
   Separate multiple group names with commas.

   The package sets this variable automatically during installation
   to protect members of the ``Domain Admins`` group.

   :Default value: ``Domain Admins``
   :Type: list

.. envvar:: ldap/acl/user/passwordreset/protected/uid

   Specifies user names that are protected
   against password resets by password reset groups.
   Separate multiple user names with commas.

   :Default value: not set
   :Type: list

.. envvar:: ldap/base

   Contains the base distinguished name (DN) of the LDAP directory.
   The base DN defines the root of the directory tree
   and serves as the search base for LDAP queries across the domain.
   The installer sets this value during the installation of the Primary Directory Node.
   You can't change it afterward.

   .. note::

      Nubus for UCS sets this variable automatically during installation.
      Don't change it manually.

   :Default value: not set
   :Type: string

.. envvar:: ldap/idletimeout

   Sets the time in seconds
   after which the LDAP server closes an idle LDAP connection.
   If you set the value to ``0``,
   the server doesn't use an idle timeout.

   :Default value: ``360``
   :Type: integer

.. envvar:: ldap/limits

   Configures OpenLDAP server limits based on the operation initiator
   or base DN.
   Separate multiple limit definitions with semicolons.
   Nubus for UCS writes each definition as an OpenLDAP ``limits`` directive
   in :file:`/etc/ldap/slapd.conf`.

   For syntax and semantics,
   see `per-database limits <https://www.openldap.org/doc/admin24/limits.html#Per-Database%20Limits>`_
   in :cite:t:`openldap-admin-guide-2.4`.

   For more information about the LDAP directory service,
   see :ref:`domain-infrastructure-ldap-directory`.

   :Default value: ``users time.soft=-1 time.hard=-1``
   :Type: string

.. envvar:: ldap/logging/exclude1

   Specifies a container or organizational unit (OU)
   to exclude from LDAP change logging.
   Set the value to the corresponding DN.

   :Default value: not set
   :Type: string

.. envvar:: ldap/logging/exclude2

   Specifies a container or organizational unit (OU)
   to exclude from LDAP change logging.
   Set the value to the corresponding DN.

   :Default value: not set
   :Type: string

.. envvar:: ldap/logging/exclude3

   Specifies a container or organizational unit (OU)
   to exclude from LDAP change logging.
   Set the value to the corresponding DN.

   :Default value: not set
   :Type: string

.. envvar:: ldap/logging/id-prefix

   Controls whether each LDAP directory logger record
   is prefixed with its transaction ID.
   If this variable is unset,
   the logger keeps the old behavior without the prefix.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean

.. envvar:: ldap/master

   Contains the fully qualified domain name of the domain's Primary Directory Node.

   :Type: string

.. envvar:: ldap/overlay/lastbind

   Controls whether the :program:`OpenLDAP` ``lastbind`` overlay module is active.
   When set to ``yes``,
   the overlay records the timestamp of the last successful LDAP bind
   in the ``authTimestamp`` attribute of the user account.
   To limit how often the overlay writes to the attribute,
   configure :envvar:`ldap/overlay/lastbind/precision`.
   After you set this variable,
   restart the ``slapd`` service for the change to take effect.

   For information about activating the overlay and its prerequisites,
   see :ref:`iam-last-bind-activate`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: ldap/overlay/lastbind/precision

   Sets the minimum time in seconds
   between updates to the ``authTimestamp`` attribute
   by the :program:`OpenLDAP` ``lastbind`` overlay module.
   When the stored timestamp isn't older than this value,
   the overlay skips the update.
   When unset,
   the overlay updates ``authTimestamp`` on every successful LDAP bind.
   After you set this variable,
   restart the ``slapd`` service for the change to take effect.

   For information about the overlay module and this variable,
   see :ref:`iam-last-bind-activate`.

   :Default value: ``3600``
   :Type: integer


.. envvar:: ldap/policy/cron

   Specifies when Nubus for UCS synchronizes UCR policy variables
   from the LDAP directory to the local system.
   UCR policies set in the directory service take effect
   on the local system after the next synchronization.
   Use standard cron schedule syntax.
   For the syntax, run :command:`man 5 crontab`.

   For information about UCR policies,
   see :ref:`system-administration-ucr-policy`.

   :Default value: ``5 * * * *``
   :Type: cron


.. envvar:: ldap/ppolicy/enabled

   Controls whether the :program:`OpenLDAP` ``ppolicy`` overlay is active
   on the local system.
   When set to ``yes``,
   the LDAP server monitors bind attempts
   according to the settings in the ``pwdPolicy`` object in the LDAP directory.
   After you set this variable,
   restart the ``slapd`` service for the change to take effect.

   This variable is available on
   :term:`Primary Directory Node` and :term:`Backup Directory Node` systems only.

   For information about configuring the OpenLDAP lockout,
   see :ref:`iam-user-lockout-openldap`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean

.. envvar:: ldap/pw-bcrypt

   Controls whether the :program:`OpenLDAP` server supports the bcrypt password hashing scheme.
   Set this variable to ``true`` to enable bcrypt as a password hashing method for user accounts.
   You must set this variable on all LDAP servers in your domain.

   When you leave this variable unset or set it to ``false``,
   the bcrypt password hashing module does not load in OpenLDAP.
   Users cannot authenticate with bcrypt password hashes.

   For information about enabling bcrypt password hashing,
   see :ref:`password-management-hashes-bcrypt`.

   :Default value: false
   :Possible values: ``true``, ``false``
   :Type: boolean


.. envvar:: ldap/server/addition

   Specifies additional LDAP servers
   that the system can use in the domain.
   System configure the primary LDAP server through
   :envvar:`ldap/server/name`.

   For information about LDAP server selection,
   see :ref:`system-administration-ldap-server`.

   :Default value: not set
   :Type: string

.. envvar:: ldap/server/name

   Specifies the primary LDAP server
   that the system uses in the domain.
   Configure additional LDAP servers with
   :envvar:`ldap/server/addition`.

   For information about LDAP server selection,
   see :ref:`system-administration-ldap-server`.

   :Default value: set automatically during installation or domain join
   :Type: string


.. envvar:: listener/debug/level

   Sets the verbosity of log messages
   that the Univention Directory Listener writes to
   :file:`/var/log/univention/listener.log`.
   Each level includes all messages from less-severe levels.
   When unset,
   the Listener logs only error messages.

   .. _ucr-reference-debug-levels-listener-notifier:

   Debug levels for listener and notifier
      :``0``: Error messages only.
      :``1``: Warnings.
      :``2``: Process messages.
      :``3``: Informational messages.
      :``4``: Debug messages.
      :``5``: Trace messages (most verbose).

   For information about reading log files and setting the debug level,
   see :ref:`listener-notifier-troubleshooting-logfiles`.

   :Default value: not set, equivalent to ``0``
   :Possible values: ``0`` to ``5``
   :Type: integer

.. envvar:: listener/module/recyclebin/deactivate

   Controls whether the *Recycle Bin* listener module is active.
   When set to ``true``,
   the listener module doesn't move deleted objects
   to the *Recycle Bin*.
   Set the variable to ``false`` to activate the listener module.

   The module processes supported UDM objects
   on the :term:`Primary Directory Node`.
   A *Recycle Bin* policy must apply to an object
   before the listener moves it to the *Recycle Bin*.

   For information about activating the *Recycle Bin*,
   see :external+uv-ucs-manual:ref:`udm-recyclebin-activate`.

   :Default value: ``true``
   :Possible values: ``true``, ``false``
   :Type: boolean

.. envvar:: listener/shares/rename

   Controls whether Nubus moves the content of a NFS or CIFS share
   when its storage path changes.
   When activated,
   Nubus moves the existing directory content to the new path.
   When unset or deactivated,
   Nubus creates a new empty directory at the new path
   and leaves the existing content at the old path.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean

.. envvar:: local/repository

   Activates and deactivates the local repository.
   When activated with the value ``yes``,
   the system uses a locally maintained repository for package updates and installations.
   This is useful in environments with multiple systems
   to reduce bandwidth consumption and enable offline updates.

   For information about creating and maintaining a local repository,
   see :ref:`lifecycle-local-repository-create-init`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean

.. envvar:: logrotate/compress

   Controls whether rotated log files are compressed with :command:`gzip`.

   For information about log rotation,
   see :ref:`system-administration-logging`.

   :Default value: ``yes``
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: logrotate/rotate

   Specifies the criterion that :program:`logrotate` uses
   to rotate log files.
   You can use time-based values such as ``daily``, ``weekly``, or ``monthly``,
   or a size-based value such as :samp:`size 50M`.

   For information about log rotation,
   see :ref:`system-administration-logging`.

   :Default value: ``weekly``
   :Type: string


.. envvar:: logrotate/rotate/count

   Specifies how many rotated log files the system keeps
   before removing older archives.

   For information about log rotation,
   see :ref:`system-administration-logging`.

   :Default value: ``12``
   :Type: positive integer


.. envvar:: mail/antispam/bodysizelimit

   Sets the maximum email size for spam checks.
   *Amavis* doesn't scan larger emails for spam.
   Specify the size in units of 1024 bytes.

   For information about spam detection,
   see :ref:`system-administration-mail-spam`.

   :Default value: ``300``
   :Type: positive integer


.. envvar:: mail/antispam/learndaily

   Controls whether the daily SpamAssassin learning job processes
   messages in the spam and ham folders.
   The job uses the messages to train a shared Bayes database.
   This variable also controls SpamAssassin automatic Bayes learning.

   For information about spam detection,
   see :ref:`system-administration-mail-spam`.

   :Default value: ``yes``
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: mail/antispam/requiredhits

   Sets the spam score threshold.
   A lower value can cause more legitimate emails to be classified as spam.

   The generated Sieve script rounds the threshold up to an integer.
   Changes to the threshold don't update the Sieve scripts of existing users.

   For information about spam detection,
   see :ref:`system-administration-mail-spam`.

   :Default value: ``5.0``
   :Possible values: nonnegative numbers with optional decimal places
   :Type: string


.. envvar:: mail/antivir

   Controls whether Postfix routes emails through *Amavis* for content filtering.
   When set to ``yes``,
   Postfix forwards emails to *Amavis*,
   which can scan them for viruses and malware.
   When unset or set to ``no``,
   Postfix doesn't forward emails to *Amavis* for content filtering.

   The :program:`univention-antivir-mail` package sets this variable to ``yes``
   during installation if it isn't already set.
   The virus scan also requires a configured virus scanner.

   For information about virus and malware detection,
   see :ref:`system-administration-mail-malware`.

   :Default value: ``no``; ``yes`` when set by the antivirus package
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: mail/antivir/spam

   Controls whether *Amavis* performs spam checks.
   Set the variable to ``no`` to deactivate spam checks.
   When the variable is unset, *Amavis* bypasses spam checks.

   After changing spam detection variables,
   restart the *Amavis* and Postfix services.

   For information about spam detection,
   see :ref:`system-administration-mail-spam`.

   :Default value: ``yes``
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: mail/archivefolder

   Specifies an email address
   that receives a blind carbon copy of incoming and outgoing emails.
   When unset,
   Postfix doesn't configure an archive address through this variable.

   For information about configuring mail archiving,
   see :ref:`system-administration-mail-server-archive-folder`.

   :Default value: not set
   :Type: string


.. envvar:: mail/dovecot/auth/cache_negative_ttl

   Sets the time to live for negative authentication results in Dovecot,
   such as when a user isn't found or a password doesn't match.
   When set to ``0``,
   Dovecot doesn't cache negative results.

   For the TTL of successful :spelling:word:`lookups`,
   see :envvar:`mail/dovecot/auth/cache_ttl`.

   For general information about the *Mail* management module,
   see :external+uv-nubus-manual:ref:`nubus-domain-mail`
   in :cite:t:`uv-nubus-manual`.

   :Default value: ``1 mins``
   :Type: string


.. envvar:: mail/dovecot/auth/cache_ttl

   Sets the time to live for cached authentication data in Dovecot.
   After the TTL expires,
   Dovecot no longer uses the cached record,
   except when the LDAP lookup fails with an internal error.

   For the TTL of negative results,
   see :envvar:`mail/dovecot/auth/cache_negative_ttl`.

   For general information about the *Mail* management module,
   see :external+uv-nubus-manual:ref:`nubus-domain-mail`
   in :cite:t:`uv-nubus-manual`.

   :Default value: ``5 mins``
   :Type: string


.. envvar:: mail/dovecot/folder/ham

   Specifies the name of the IMAP folder for legitimate emails
   used to train the spam filter.
   When the variable is unset or set to ``none``,
   Dovecot doesn't configure the folder for automatic creation.
   Avoid changing the folder name after creating user accounts.

   For information about spam filter training,
   see :ref:`system-administration-mail-spam`.

   :Default value: ``Ham``
   :Type: string


.. envvar:: mail/dovecot/folder/spam

   Specifies the name of the IMAP folder for spam.
   The generated Sieve script moves messages classified as spam
   to this folder.
   When the variable is unset or set to ``none``,
   Dovecot doesn't configure the folder for automatic creation.
   Avoid changing the folder name after creating user accounts.

   For information about spam detection,
   see :ref:`system-administration-mail-spam`.

   :Default value: ``Spam``
   :Type: string

.. envvar:: mail/dovecot/limits/default_client_limit

   Sets the default maximum number of concurrent client connections
   for a Dovecot service.
   Individual services can have separate limits.
   Process limits can also restrict the number of connections.

   For information about connection and process limits,
   see :ref:`system-administration-mail-server-limits`.

   :Default value: ``400``
   :Type: integer


.. envvar:: mail/dovecot/location/separate_index

   Controls whether Dovecot stores index files separately from mail files.
   When you set this variable to ``yes``,
   Dovecot stores the index files on the local server.
   This setting can improve performance when you store mail files on NFS.

   For information about mail storage on NFS,
   see :ref:`system-administration-mail-server-nfs`.

   :Default value: ``no``
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: mail/dovecot/mailbox/delete

   Controls whether Dovecot deletes a user's IMAP mailbox
   when you delete the corresponding user account.
   When you activate this variable,
   Dovecot removes the mailbox together with the account.
   When you leave this variable unset or deactivate it,
   Dovecot retains the mailbox after you delete the account.

   For general information about the *Mail* management module,
   see :external+uv-nubus-manual:ref:`nubus-domain-mail`
   in :cite:t:`uv-nubus-manual`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: mail/dovecot/mailbox/rename

   Controls whether Dovecot renames a user's IMAP mailbox
   when the user's primary email address changes.
   The mailbox name corresponds to the primary email address,
   not to the username.
   When you activate this variable,
   Dovecot renames the mailbox to match the new primary email address.

   .. caution::

      When unset or deactivated,
      the mailbox retains the old name
      and the user can no longer access their previous emails
      after the primary email address changes.

   For general information about the *Mail* management module,
   see :external+uv-nubus-manual:ref:`nubus-domain-mail`
   in :cite:t:`uv-nubus-manual`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: mail/dovecot/process/dotlock_use_excl

   Controls whether Dovecot relies on the ``O_EXCL`` flag
   when creating :spelling:word:`dotlock` files.
   For NFSv2, set this variable to ``no``.

   For information about mail storage on NFS,
   see :ref:`system-administration-mail-server-nfs`.

   :Default value: ``yes``
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: mail/dovecot/process/lock_method

   Specifies the locking method that Dovecot uses for index files.
   When you use NFS without a working lock manager,
   you can use ``dotlock``.
   The ``flock`` method doesn't work on NFS.

   For information about mail storage on NFS,
   see :ref:`system-administration-mail-server-nfs`.

   :Default value: ``fcntl``
   :Possible values: ``fcntl``, ``flock``, ``dotlock``
   :Type: string


.. envvar:: mail/dovecot/process/mail_fsync

   Controls when Dovecot uses ``fsync()`` or ``fdatasync()``
   to synchronize changes to storage.

   When :envvar:`mail/dovecot/process/mail_nfs_index` is set to ``yes``,
   the generated Dovecot configuration uses ``always``
   regardless of this variable's value.

   For information about mail storage on NFS,
   see :ref:`system-administration-mail-server-nfs`.

   :Default value: ``optimized``
   :Possible values: ``optimized``, ``always``, ``never``
   :Type: string


.. envvar:: mail/dovecot/process/mail_nfs_index

   Controls whether Dovecot flushes NFS caches
   after writing index files.

   When set to ``yes``,
   the generated Dovecot configuration also uses ``mmap_disable = yes``
   and ``mail_fsync = always``.
   These settings don't change the corresponding UCR variables.

   For information about mail storage on NFS,
   see :ref:`system-administration-mail-server-nfs`.

   :Default value: ``no``
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: mail/dovecot/process/mail_nfs_storage

   Controls whether Dovecot flushes NFS caches as needed
   when you store mail data on NFS.

   For information about mail storage on NFS,
   see :ref:`system-administration-mail-server-nfs`.

   :Default value: ``no``
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: mail/dovecot/process/mmap_disable

   Controls whether Dovecot uses ``mmap()`` for mail index files.
   Set this variable to ``yes`` to prevent the use of ``mmap()``.

   When you set :envvar:`mail/dovecot/process/mail_nfs_index` to ``yes``,
   Dovecot doesn't use ``mmap()``,
   regardless of this variable's value.

   For information about mail storage on NFS,
   see :ref:`system-administration-mail-server-nfs`.

   :Default value: ``no``
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: mail/dovecot/quota/warning/subject

   Specifies the subject of mailbox quota warning emails.

   The Dovecot package sets this variable during installation
   if it isn't already set.
   For the warning message text and thresholds,
   see :envvar:`mail/dovecot/quota/warning/text`.

   For information about mailbox quotas,
   see :ref:`system-administration-mail-quota`.

   :Default value: ``Quota-Warning``
   :Type: string


.. envvar:: mail/dovecot/quota/warning/text

   Identifies the family of variables
   that configure mailbox quota warning thresholds and message texts.
   The variable name follows the pattern
   :samp:`mail/dovecot/quota/warning/text/{PERCENT}`,
   where :samp:`{PERCENT}` is a number from ``0`` to ``100``
   without a percent sign.
   The variable value is the warning email text.

   If the text contains ``$PERCENT``,
   the warning script replaces its first occurrence
   with the threshold value.
   If no warning text variables have a nonempty value,
   Dovecot doesn't configure quota warnings.

   The Dovecot package configures
   :envvar:`mail/dovecot/quota/warning/text/80` and
   :envvar:`mail/dovecot/quota/warning/text/95` during installation.
   Configure the email subject with
   :envvar:`mail/dovecot/quota/warning/subject`.

   For information about mailbox quotas,
   see :ref:`system-administration-mail-quota`.

   :Default value: depends on the threshold
   :Type: string


.. envvar:: mail/dovecot/quota/warning/text/80

   Specifies the warning email text for the 80% mailbox quota threshold.
   The Dovecot package sets this variable during installation
   if it isn't already set.

   For information about warning text variables and the ``$PERCENT`` placeholder,
   see :envvar:`mail/dovecot/quota/warning/text`.

   :Default value: ``Your mailbox is filled to over $PERCENT%.``
   :Type: string


.. envvar:: mail/dovecot/quota/warning/text/95

   Specifies the warning email text for the 95% mailbox quota threshold.
   The Dovecot package sets this variable during installation
   if it isn't already set.

   For information about warning text variables and the ``$PERCENT`` placeholder,
   see :envvar:`mail/dovecot/quota/warning/text`.

   :Default value: ``Attention: Your mailbox is already filled to over $PERCENT%. Please delete some messages or contact your administrator.``
   :Type: string

.. envvar:: mail/hosteddomains

   Contains the mail domains configured in the Nubus for UCS domain.
   Nubus sets this variable automatically
   when you create or remove mail domains
   through the *Mail* module in the *Management UI*.

   For general information about the *Mail* management module,
   see :external+uv-nubus-manual:ref:`nubus-domain-mail`
   in :cite:t:`uv-nubus-manual`.

   .. note::

      Don't set this variable directly.
      Manage mail domains through the *Management UI* instead.

   :Default value: not set
   :Type: string


.. envvar:: mail/messagesizelimit

   Sets the maximum size in bytes for incoming and outgoing emails.
   A value of ``0`` removes the size limit.
   Base64 encoding increases the size of email attachments
   by approximately one third.

   The Postfix package sets this variable during installation
   if it isn't already set.

   For information about the maximum mail size,
   see :ref:`system-administration-mail-server-mail-size`.

   :Default value: ``10240000``
   :Type: integer


.. envvar:: mail/postfix/mastercf/options/smtp/smtpd_sasl_auth_enable

   Controls the Postfix ``smtpd_sasl_auth_enable`` option
   for the SMTP service.
   Set this variable to ``yes`` to allow authentication
   for email submission on port 25.

   When unset,
   this variable doesn't provide a service-specific override.
   The effective setting can depend on the global Postfix configuration.

   For information about SMTP ports,
   see :ref:`system-administration-mail-server-smtp-ports`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: mail/postfix/policy/listfilter

   Controls whether Postfix enforces sender restrictions
   for mail groups and mailing lists configured in the *Management UI*.
   When activated,
   only permitted senders can write to those groups and lists.
   When unset,
   any user can send to mail groups and mailing lists.

   For general information about the *Mail* management module,
   see :external+uv-nubus-manual:ref:`nubus-domain-mail`
   in :cite:t:`uv-nubus-manual`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: mail/postfix/postscreen/

   Identifies the family of UCR variables that configure
   the Postfix :program:`postscreen` service.
   The prefix itself isn't a configuration variable.

   To activate the service,
   use :envvar:`mail/postfix/postscreen/enabled`.

   For information about listing and configuring the variables,
   see :ref:`system-administration-mail-server-post-screen`.

   :Type: variable family


.. envvar:: mail/postfix/postscreen/enabled

   Controls whether Postfix uses :program:`postscreen`
   to check incoming SMTP connections before passing them to ``smtpd``.

   For information about additional connection checks,
   see :ref:`system-administration-mail-server-post-screen`.

   :Default value: ``no``
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: mail/postfix/softbounce

   Controls whether Postfix uses soft bounces.
   When set to ``yes``,
   Postfix changes permanent SMTP rejection responses
   into temporary responses and keeps undeliverable mail in the queue.

   For information about soft bounces,
   see :ref:`system-administration-mail-server-soft-bounce`.

   :Default value: not set, equivalent to ``no``
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: mail/postfix/tls/policy/maps

   Specifies the lookup maps
   that the Postfix SMTP client uses for TLS security policies.

   For information about TLS policies for a relay host,
   see :ref:`system-administration-mail-server-relay-host-sending`.

   :Default value: ``hash:/etc/postfix/tls_policy``
   :Type: string


.. envvar:: mail/relayauth

   Controls whether Postfix authenticates
   when sending email through a relay host.
   When set to ``yes``,
   configure the relay host credentials in :file:`/etc/postfix/smtp_auth`.

   For information about configuring relay authentication,
   see :ref:`system-administration-mail-server-relay-host-sending`.

   :Default value: not set, equivalent to ``no``
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: mail/relayhost

   Specifies the mail relay server
   that Postfix uses to forward outgoing email to non-local addresses.
   When unset,
   Postfix resolves the responsible mail server directly
   by querying the MX record in DNS.
   When set,
   Postfix forwards all outgoing email to this server,
   which then handles further delivery.
   Enter the server as a fully qualified domain name (FQDN).

   For general information about the *Mail* management module,
   see :external+uv-nubus-manual:ref:`nubus-domain-mail`
   in :cite:t:`uv-nubus-manual`.

   :Default value: not set
   :Type: string

.. envvar:: monitoring/dns/lookup-domain

   Specifies the domain name that the DNS monitoring check uses
   to test DNS resolution.
   The :program:`univention-monitoring-client` package uses this variable
   for the ``UNIVENTION_DNS`` check.
   When unset,
   the check uses ``www.univention.de``.

   If the UCS domain has no DNS forwarder,
   you can set this variable to the fully qualified domain name (FQDN)
   of the :term:`Primary Directory Node`.

   For information about the DNS monitoring check,
   see :ref:`monitoring-preconfigured-checks-dns`.

   :Default value: ``www.univention.de``
   :Type: string

.. envvar:: monitoring/nfs/allnfs

   Controls which NFS mounts the NFS monitoring check includes.
   When set to ``true``,
   the check includes all NFS mounts from :file:`/etc/fstab`.
   When unset or set to ``false``,
   the check includes only NFS mounts
   that aren't marked with the ``noauto`` option.

   The :program:`univention-monitoring-client` package uses this variable
   for the NFS status check.

   :Default value: ``true``
   :Possible values: ``true``, ``false``, not set
   :Type: boolean

.. envvar:: monitoring/nmbd/query-wins-hosts

   Specifies which host pairs the NMBD monitoring check uses
   for NetBIOS name resolution tests.
   The variable must contain a comma-separated list of entries.
   Each entry consists of two hostnames separated by a blank.

   For each entry,
   the check sends a unicast query to the second hostname
   to resolve the first hostname.

   If this variable is unset,
   the check uses the local hostname for both values.

   Example:

   .. code-block:: none

      host1 wins1,host2 wins2

   The :program:`univention-monitoring-client` package uses this variable
   for the ``UNIVENTION_NMBD`` check.

   :Default value: not set
   :Type: list

.. envvar:: monitoring/printerqueue/printers

   Specifies the printers whose queues the printer queue monitoring check monitors.
   Set the value to one or more printer names separated by blanks.
   If a printer name contains blanks,
   quote it accordingly.

   The :program:`univention-monitoring-client` package uses this variable
   for the printer queue monitoring check.

   :Default value: not set
   :Type: string

.. envvar:: nameserver1

   Set the first DNS server the system uses for name resolution.

   For information about configuring name servers,
   see :ref:`system-administration-network-name-servers`.

   :Type: string


.. envvar:: nameserver2

   Set the second DNS server the system uses for name resolution.
   For details about the name server,
   see :envvar:`nameserver1`.

   :Type: string


.. envvar:: nameserver3

   Set the third DNS server the system uses for name resolution.
   For details about the name server,
   see :envvar:`nameserver1`.

   :Type: string

.. envvar:: notifier/debug/level

   Sets the verbosity of log messages
   that the Univention Directory Notifier writes to
   :file:`/var/log/univention/notifier.log`.
   Each level includes all messages from less-severe levels.
   When unset,
   the Notifier logs only error messages.

   For the debug levels,
   see :ref:`ucr-reference-debug-levels-listener-notifier`.

   For information about reading log files and setting the debug level,
   see :ref:`listener-notifier-troubleshooting-logfiles`.

   :Default value: not set, equivalent to ``0``
   :Possible values: ``0`` to ``5``
   :Type: integer

.. envvar:: nscd/debug/level

   Sets the verbosity of NSCD log messages.
   When set to a value greater than ``0``,
   NSCD writes debug output to :file:`/var/log/nscd.log`.

   For information about NSCD configuration,
   see :ref:`system-administration-system-services`.

   :Default value: ``0``
   :Type: integer


.. envvar:: nscd/hosts/maxdbsize

   Sets the size in bytes of the NSCD host cache database.
   Increase this value when
   :envvar:`nscd/hosts/size` is set to a high value.

   For information about NSCD configuration,
   see :ref:`system-administration-system-services`.

   :Default value: not set
   :Type: positive integer


.. envvar:: nscd/hosts/positive_time_to_live

   Sets how long, in seconds,
   NSCD keeps successful host lookup results in the cache.

   For information about NSCD configuration,
   see :ref:`system-administration-system-services`.

   :Default value: ``3600``
   :Type: integer


.. envvar:: nscd/hosts/size

   Sets the size of the NSCD cache for host entries.
   The value should be at least as large
   as the number of hosts registered in DNS.

   For information about NSCD configuration,
   see :ref:`system-administration-system-services`.

   :Default value: ``6007``
   :Type: positive integer


.. envvar:: nscd/threads

   Sets the number of threads
   that NSCD starts to process requests.
   When unset,
   NSCD uses five threads.

   For information about NSCD configuration,
   see :ref:`system-administration-system-services`.

   :Default value: ``5``
   :Type: positive integer

.. envvar:: nss/group/cachefile

   If activated,
   Nubus exports all group data to a cache file.
   The NSS module *extrausers* includes the exported data.
   This results to significant performance improvements in large environments.
   If the variable isn't set, the cache file is activated.

   For information about where this variable applies,
   see :ref:`ucs-operation-groups-management-cache`.

   :Default value: ``yes``
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean

.. envvar:: nss/group/cachefile/check_member

   If activated, the group cache export verifies
   whether the exported group members are still present in the LDAP directory.
   If you only use user management methods through the *Users* and *Groups* management module,
   this validation isn't necessary and you can deactivate it.

   For information about where this variable applies,
   see :ref:`ucs-operation-groups-management-cache`.

   :Possible values: ``true``, ``false``, not set
   :Type: boolean

.. envvar:: nss/group/cachefile/invalidate_interval

   If Nubus uses the group cache file, see :envvar:`nss/group/cachefile` UCR variable,
   Nubus exports the group data to the cache file in the interval specified here.
   The interval is in cron format, see :command:`man 5 crontab`
   or `crontab(5) <https://manpages.debian.org/bookworm/cron/crontab.5.en.html>`_.

   For information about where this variable applies,
   see :ref:`ucs-operation-groups-management-cache`.

   :Type: cron

.. envvar:: nss/group/cachefile/invalidate_on_changes

   If Nubus has this variable activated and the group cache file has been enabled,
   see the :envvar:`nss/group/cachefile` UCR variable,
   the Nubus automatically regenerates the cache file
   whenever a domain administrator edits a group in the *Management UI*.
   If this variable isn't set, the functionality is enabled.

   For information about where this variable applies,
   see :ref:`ucs-operation-groups-management-cache`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean

.. envvar:: nssldap/bindpolicy

   Controls how the LDAP NSS module behaves
   when the LDAP server is unavailable.
   By default,
   the module tries to connect again.
   If you set this variable to ``soft``,
   the module doesn't try again.

   :Default value: not set
   :Possible values: ``soft``, not set
   :Type: string

.. envvar:: ntp/signed

   Controls whether Samba signs NTP replies.
   Windows clients joined to a Samba domain
   require signed NTP time replies.

   For information about time synchronization,
   see :ref:`system-administration-time-zone-synchronization`.

   :Default value: ``yes``
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean

.. envvar:: pam/session/loginuid

   Enables the PAM module ``pam_loginuid`` for the services ``cron``, ``login``
   and ``sshd``. It sets the process attribute ``loginuid`` when opening the
   session, so audit events (``auditd``) contain the user ID (``auid``) and
   session ID (``ses``) of the login.

   :Default value: ``true``
   :Possible values: ``true``, ``false``
   :Type: boolean


.. envvar:: password/hashing/bcrypt

   Controls whether Nubus for UCS uses bcrypt for hashing user passwords in the directory service.
   When you set this variable to ``true``,
   Nubus hashes new or changed user passwords with bcrypt instead of the default SHA-512 algorithm.
   Existing passwords keep their original hashing algorithm.
   Only new passwords use the new algorithm.

   You must set :envvar:`ldap/pw-bcrypt` to ``true`` on all LDAP servers
   before you activate this variable.

   Nubus for UCS limits bcrypt passwords to a maximum of 72 characters.

   For information about activating bcrypt password hashing,
   see :ref:`password-management-hashes-bcrypt`.

   :Default value: false
   :Possible values: ``true``, ``false``
   :Type: boolean


.. envvar:: password/hashing/bcrypt/cost_factor

   Sets the bcrypt cost factor,
   which increases password security by slowing down the hashing computation.
   Higher values require more time to hash a password,
   making brute-force attacks more expensive.
   However, higher values also slow down legitimate password changes and authentication.

   The cost factor must be an integer between 4 and 31.
   Each increment approximately doubles the hashing time.

   This setting only affects newly created or changed user passwords.
   Existing bcrypt hashes with a different cost factor remain unchanged.

   For information about configuring bcrypt settings,
   see :ref:`password-management-hashes-bcrypt-settings`.

   :Default value: ``12``
   :Possible values: Integer between ``4`` and ``31``
   :Type: positive integer


.. envvar:: password/hashing/bcrypt/prefix

   Specifies the bcrypt variant identifier to use when hashing passwords.
   Different bcrypt variants have different properties and compatibility levels.

   The recommended value is ``2b``, which is the patched bcrypt variant
   and the current standard for most systems.
   The value ``2a`` represents the original bcrypt variant and isn't recommended.
   The values ``2x`` and ``2y`` are legacy variants, and you rarely use them.

   This setting only affects newly created or changed user passwords.
   Existing bcrypt hashes with a different prefix remain unchanged.

   For information about configuring bcrypt settings,
   see :ref:`password-management-hashes-bcrypt-settings`.

   :Default value: ``2b``
   :Possible values: ``2a``, ``2b``, ``2x``, ``2y``
   :Type: string


.. envvar:: password/hashing/method

   Specifies the password hashing algorithm to use when storing user passwords in the directory service.
   You can choose between MD5, SHA-256, or SHA-512.
   Each algorithm offers a different balance between compatibility and security.

   MD5
      Deprecated and less secure than the SHA algorithms.
      Do not use MD5 for new installations.

   SHA-256
      More secure than MD5.
      Suitable for most deployments.

   SHA-512
      More secure than SHA-256.
      Recommended for new installations and systems with high-security requirements.

   The hashing algorithm only affects newly created or changed user passwords.
   Existing passwords keep their original hashing algorithm.

   To use bcrypt as the hashing method instead,
   see :envvar:`password/hashing/bcrypt`.

   For information about password hashing,
   see :ref:`password-management-hashes`.

   :Default value: ``SHA-512``
   :Possible values: ``MD5``, ``SHA-256``, ``SHA-512`` (case-insensitive)
   :Type: string


.. envvar:: password/quality/credit/digits

   Defines the minimum required number of digits for passwords.
   A newly defined password must include at least this many digits.

   If the password policy has the option *Password quality check* activated,
   Nubus runs additional checks including dictionary checks,
   for password changes in *Management UI* (UMC), Samba, and Kerberos.

   For more information,
   see :ref:`password-management-policies`.

   :Default value: not set
   :Type: integer

.. envvar:: password/quality/credit/lower

   Defines the minimum required number of lowercase letters for passwords.
   A newly defined password must include at least this many lowercase letters.

   If the password policy has the option *Password quality check* activated,
   Nubus runs additional checks, including dictionary checks,
   for password changes in *Management UI* (UMC), Samba, and Kerberos.

   For more information,
   see :ref:`password-management-policies`.

   :Default value: not set
   :Type: integer

.. envvar:: password/quality/credit/other

   Defines the minimum required number of characters in the user password
   that are neither letters nor digits.
   A newly defined password must include at least this many characters.

   If the password policy has the option *Password quality check* activated,
   Nubus runs additional checks including dictionary checks,
   for password changes in *Management UI* (UMC), Samba, and Kerberos.

   For more information,
   see :ref:`password-management-policies`.

   :Default value: not set
   :Type: integer

.. envvar:: password/quality/credit/upper

   Defines the minimum required number of uppercase letters for passwords.
   A newly defined password must include at least this many uppercase letters.

   If the password policy has the option *Password quality check* activated,
   Nubus runs additional checks including dictionary checks,
   for password changes in *Management UI* (UMC), Samba, and Kerberos.

   For more information,
   see :ref:`password-management-policies`.

   :Default value: not set
   :Type: integer

.. envvar:: password/quality/forbidden/chars

   Defines the characters and digits
   that aren't allowed in passwords.
   A newly defined password must not contain these characters.

   If the password policy has the option *Password quality check* activated,
   Nubus runs additional checks including dictionary checks,
   for password changes in *Management UI* (UMC), Samba, and Kerberos.

   For more information,
   see :ref:`password-management-policies`.

   :Default value: not set
   :Type: string


.. envvar:: password/quality/length/min

   When changing passwords through *Univention Portal*, *Management UI*,
   *Directory Manager* or Kerberos without Samba,
   UCS checks whether the new password meets the minimum length requirement.

   You can define the minimum length through the following approaches:

   * Use this UCR variable to define the minimum password length locally per Nubus for UCS node.
     The value applies to all user accounts.

   * You can use *Policy: Passwords*, type ``policies/pwhistory``,
     to override the value defined in this UCR variable.
     The values of the policy apply to user accounts
     that are subject to the policy.
     The policy takes precedence over the UCR variable.

     If the policy has *Password quality check* activated,
     :program:`python-cracklib` demands a minimum password length of 4 characters.

   The UCR variable can have the following values:

   * Integer to define the minimum password length as number of characters.

   * The value ``yes`` applies checks from :program:`python-cracklib`.

   * The value ``sufficient`` doesn't include :program:`python-cracklib` checks.

   :Default value: not set
   :Type: string

   .. seealso::

      :ref:`password-management-policies`
         for context information about password policies in Nubus for UCS.

      :external+uv-nubus-manual:ref:`nubus-user-password-management-module`
         in :cite:t:`uv-nubus-manual`
         for information about *Policy: Passwords* in the *Policies module* in the *Management UI*.


.. envvar:: password/quality/mspolicy

   Defines the standard Microsoft password complexity criteria.

   The values ``yes``, ``1``, or ``true``
   activate the standard Microsoft password complexity criteria
   in addition to the other criteria validated with :program:`python-cracklib`.
   The value ``sufficient`` only applies the standard Microsoft password complexity criteria
   without :program:`python-cracklib`.
   The default value is unset and corresponds to the value ``false``.

   For more information,
   see :ref:`password-management-policies`.

   :Default value: not set
   :Type: string

.. envvar:: password/quality/required/chars

   Defines individual characters as required for passwords.
   A newly defined password must include the specified characters.

   If the password policy has the option *Password quality check* activated,
   Nubus runs additional checks including dictionary checks,
   for password changes in *Management UI* (UMC), Samba, and Kerberos.

   For more information,
   see :ref:`password-management-policies`.

   :Default value: not set
   :Type: string

.. envvar:: password/samba/nthash

   Controls whether Univention Directory Manager (UDM) generates
   the ``sambaNTPassword`` attribute when a password changes.
   When set to ``true``,
   UDM generates the NT hash.
   When set to ``false``,
   UDM doesn't generate the NT hash
   and removes an existing value when the password next changes.

   Deactivating this variable can disrupt services
   that require NT hashes,
   including Active Directory Connection password synchronization,
   Squid NTLM authentication, and RADIUS MS-CHAP or NTLM authentication.

   For information about removing existing NT hashes,
   see :ref:`security-hardening-kerberos-remove-nt-hashes`.

   :Default value: ``true``
   :Possible values: ``true``, ``false``
   :Type: boolean

.. envvar:: pkgdb/scan

    Controls whether Nubus for UCS systems report software installations
    to the software monitor.
    When activated with the value ``yes``
    or the variable isn't set,
    the system tracks software installations, deinstallations, and updates
    in the software monitor database.
    When set to ``no``,
    the system doesn't record software changes in the software monitor.

    For information about temporarily deactivating monitoring,
    see :ref:`lifecycle-software-monitor-configuration`.
    For information about the software monitor,
    see :ref:`lifecycle-software-monitor`.

    :Default value: not set
    :Possible values: ``yes``, ``no``, not set
    :Type: boolean


.. envvar:: portal/auth-mode

   Specifies the mechanism
   that the *Portal* uses to authenticate a user
   when clicking the :guilabel:`Login` in the *Portal* sidebar.
   For the values ``saml`` and ``oidc``
   the clients have to resolve the name of the single sign-on server
   and retrieve a trustworthy and valid certificate.

   :Default value: ``ucs``
   :Type: string
   :Possible values: ``saml``, ``oidc``, ``ucs``


.. envvar:: portal/default-dn

   Specifies the LDAP distinguished name of the portal object
   that holds the configuration for the *Portal*.
   After you change this variable,
   run :command:`univention-portal update` to apply the change.

   :Default value: :samp:`cn=domain,cn=portal,cn=portals,cn=univention,{ldap/base}`
   :Type: string


.. envvar:: portal/reload-tabs-on-logout

   If activated,
   the *Management UI* sets up a persistent connection
   to the user's web browser.
   It notifies all Univention Portal browser tabs of a sign-out
   and causes them to reload.

   :Default value: ``false``
   :Type: boolean


.. envvar:: proxy/http

   The system uses this HTTP proxy server for HTTP connections.
   Enter the proxy URL, including the port and authentication credentials when needed.

   Examples:

   * Without authentication: :samp:`http://192.168.1.100:3128`
   * With authentication: :samp:`http://{<Username>}:{<Password>}@192.168.1.100:3128`

   When you set this variable,
   the system creates an ``http_proxy`` environment variable
   in :file:`/etc/profile`
   for use by command line tools and system utilities.

   For information about proxy configuration,
   see :ref:`system-administration-proxy-configuration`.

   :Default value: not set
   :Type: string

.. envvar:: proxy/https

   The system uses this proxy server for HTTPS connections.
   Provide a proxy URL,
   optionally including port and authentication credentials.

   Examples:

   * Without authentication: :samp:`https://192.168.1.100:3128`
   * With authentication: :samp:`https://{<Username>}:{<Password>}@192.168.1.100:3128`

   When you set this variable,
   the system creates an ``https_proxy`` environment variable
   in :file:`/etc/profile`
   for use by command line tools and system utilities.
   If you don't set :envvar:`proxy/https`,
   the system uses :envvar:`proxy/http` for HTTPS connections.

   For information about proxy configuration,
   see :ref:`system-administration-proxy-configuration`.

   :Default value: not set
   :Type: string

.. envvar:: proxy/no_proxy

   A comma-separated list of domain names that bypass the proxy.

   Example: :samp:`localhost,127.0.0.1,internal.example.com`

   Subdomains inherit proxy exclusions from parent domains.
   For example, if you exclude ``example.com``,
   the system also excludes ``mail.example.com`` and ``www.example.com``.

   For information about excluding domains from proxy access,
   see :ref:`system-administration-proxy-exclusions`.

   :Default value: not set
   :Type: comma-separated list of strings


.. envvar:: quota/logfile

   Specifies the file where :command:`univention-user-quota` logs
   the evaluation and activation of quota settings.

   If the variable isn't set,
   the command writes its log output to :file:`/dev/null`.

   For information about quota evaluation during sign-in,
   see :ref:`system-administration-shares-quota-evaluation`.

   :Default value: not set
   :Type: string


.. envvar:: quota/userdefault

   Controls whether the system evaluates and applies
   quota settings defined in the management system during sign-in.

   The PAM stack calls :command:`univention-user-quota`
   to evaluate and apply the settings.
   Set this variable to ``no`` to deactivate the evaluation.
   Disabling the evaluation doesn't remove existing file system quotas.

   For information about quota evaluation during sign-in,
   see :ref:`system-administration-shares-quota-evaluation`.

   :Default value: not set; evaluation is active
   :Type: boolean


.. envvar:: repository/mirror/basepath

   Specifies the base directory where the local repository mirror is stored.
   The directory is used by the :command:`univention-repository-create`
   and :command:`univention-repository-update` commands
   to store mirrored packages and repository metadata.

   For information about managing disk space in local repositories,
   see :ref:`lifecycle-local-repository-maintenance-disk-space`.

   :Default value: ``/var/lib/univention-repository``
   :Type: string


.. envvar:: repository/mirror/server

   Specifies the upstream repository server
   from which the local mirror retrieves packages and updates.
   The value must be a fully qualified domain name or IP address.

   For information about configuring a local repository to use a different upstream server,
   see :ref:`lifecycle-local-repository-create-multiple-locations`.

   :Default value: ``https://updates.software-univention.de``
   :Type: string


.. envvar:: repository/mirror/sources

   Controls whether the local repository mirror includes source packages.
   When activated with the value ``yes``,
   the mirror downloads and stores source packages in addition to binary packages.
   Deactivating this variable reduces the storage space required for the mirror.

   For information about managing disk space in local repositories,
   see :ref:`lifecycle-local-repository-maintenance-disk-space`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean

.. envvar:: repository/mirror/version/end

   If the mirroring of the repository is active,
   see :envvar:`local/repository`,
   this variable is set each time
   to the UCS version which was last retrieved from the mirror.

   :Default value: not set, uses current system version
   :Type: string

.. envvar:: repository/mirror/version/start

   If the mirroring of the repository is active,
   see :envvar:`local/repository`,
   this variable configures the lowest UCS version
   which is retrieved from the mirror.

   For information about major versions,
   see :ref:`lifecycle-versioning-release-types-major`.

   :Default value: not set, uses current major version
   :Type: string


.. envvar:: repository/online/component/.*/unmaintained

   Controls whether to allow installation of unmaintained packages from additional repositories.
   When activated with the value ``yes``,
   the system permits installation of packages marked as unmaintained
   from non-official repository components.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean

   .. deprecated:: UCS 5.0-3

      This variable is **deprecated since UCS 5.0-3**.
      The *Univention Configuration Registry* management module
      in the *Management UI*.
      Don't use it in new configurations.

   Impact on existing configurations
       If you have this variable set in your UCR configuration,
       the system silently ignores it.
       The system only uses the *maintained* branch
       for all repository components.

   Primary alternative
       Use component-specific configuration
       through :envvar:`repository/online/component/COMPONENTNAME`
       to enable or disable entire components.
       This is the recommended and simplest migration path.

       **Example:** To deactivate the optional component :samp:`{MYCOMPONENT}`,
       set :samp:`repository/online/component/{MYCOMPONENT}` to ``no``.

   Advanced alternative
       For more granular control,
       you can use :samp:`repository/online/component/{COMPONENTNAME}/server`
       to point to a custom repository
       that only provides the packages you need.


.. envvar:: repository/online/component/COMPONENTNAME

   Enables or disables a specific repository component.
   Set the variable to ``no`` to exclude the component from synchronization.
   Leave the variable unset to use the default behavior.

   :samp:`{COMPONENTNAME}` is a placeholder for the actual component name.
   Multiple components can be configured by using different :samp:`{COMPONENTNAME}` values.

   .. note::

      This variable is the recommended replacement
      for the deprecated :envvar:`repository/online/component/.*/unmaintained`
      variable, which is no longer available since UCS 5.0-3.

   For information about excluding optional components,
   see :ref:`lifecycle-local-repository-maintenance-disk-space`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: repository/online/server

   Specifies the repository server URL used for online package updates and installations.
   The value must be a fully qualified URL pointing to a valid APT repository.

   For information about configuring the repository server,
   see :ref:`lifecycle-local-repository-configuration`.

   :Default value: ``https://updates.software-univention.de``
   :Type: string


.. envvar:: samba/enable-msdfs

   Controls whether Samba supports the Microsoft Distributed File System (MSDFS).
   When set to ``yes``,
   Samba allows MSDFS-capable clients to browse MSDFS trees.
   When unset or set to ``no``,
   Samba deactivates MSDFS support.

   The :program:`univention-samba4` package sets this variable to ``yes``
   during installation if it isn't already set.
   Restart Samba after changing the variable.

   For information about configuring MSDFS shares,
   see :ref:`system-administration-shares-msdfs`.

   :Default value: not set; ``yes`` when set by the Samba 4 package
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: saml/idp/selfservice/check_email_verification

   If activated,
   users that have registered themselves
   through the :program:`Self Service` app
   need to verify their email address first
   before they can sign in.

   You must set this UCR variable
   on the :term:`UCS Primary Directory Node`
   and all :term:`UCS Backup Directory Node`\s.
   The variable has no effect on accounts
   created by user accounts from the ``Domain Admins`` group.

   For more information,
   see :ref:`end-user-self-service-registration-account-activation`.

   :Default value: ``false``
   :Type: boolean

.. envvar:: security/packetfilter/disabled

   Controls whether Nubus for UCS uses the Univention Firewall.
   When set to ``true`` or ``on``,
   UCS deactivates the firewall.
   When unset or set to any other value,
   UCS uses the firewall.

   To remove existing firewall rules after deactivating the firewall,
   run :command:`service univention-firewall flush`.

   :Default value: not set
   :Possible values: ``true``, ``on``, ``false``, ``off``, not set
   :Type: boolean

.. envvar:: server/role

   Contains the system role of the system.
   You can't change this setting after a domain join.

   For information about system roles,
   see :ref:`domain-infrastructure-system-roles`.

   :Type: string

.. envvar:: squid/allowfrom

   Specifies additional networks from which clients can access the proxy
   when Squid controls access by network address.
   Use CIDR notation and separate multiple networks with spaces.
   Set the variable to ``all`` to allow access from all networks.

   For information about restricting access by network,
   see :ref:`system-administration-web-proxy-restrict-to-permitted-networks`.

   :Default value: not set
   :Possible values: space-separated networks in CIDR notation, or ``all``
   :Type: list


.. envvar:: squid/auth/allowed_groups

   Restricts authenticated proxy access to members of the specified LDAP groups.
   Enter the groups' ``cn`` values
   and separate multiple names with semicolons.
   Don't add spaces around the semicolons.
   If you leave the variable unset or empty,
   Squid doesn't apply a group restriction.

   To use the group restriction,
   enable a proxy authentication mechanism.

   For information about proxy authentication,
   see :ref:`system-administration-web-proxy-authentication`.

   :Default value: not set
   :Type: list


.. envvar:: squid/basicauth

   Controls whether Squid offers LDAP-based Basic authentication.
   Set the variable to ``yes`` to enable this authentication mechanism.

   For information about proxy authentication,
   see :ref:`system-administration-web-proxy-authentication`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: squid/cache

   Controls whether Squid caches web content.
   Set the variable to ``no`` to deactivate caching.

   For information about configuring the cache,
   see :ref:`system-administration-web-proxy-caching-web`.

   :Default value: ``yes``
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: squid/httpport

   Specifies the TCP port on which Squid accepts proxy connections.
   If you leave the variable unset,
   Squid uses port ``3128``.

   For information about changing the port and configuring the firewall,
   see :ref:`system-administration-web-proxy-ports-proxy`.

   :Default value: not set, equivalent to ``3128``
   :Type: port number


.. envvar:: squid/krb5auth

   Controls whether Squid offers Kerberos authentication.
   Set the variable to ``yes`` to enable this authentication mechanism.
   You must also install the :program:`univention-squid-kerberos` package
   on the proxy server.

   For information about proxy authentication,
   see :ref:`system-administration-web-proxy-authentication`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: squid/ntlmauth

   Controls whether Squid offers NTLM authentication.
   Set the variable to ``yes`` to enable this authentication mechanism.

   For information about proxy authentication,
   see :ref:`system-administration-web-proxy-authentication`.

   :Default value: not set
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: squid/ntlmauth/keepalive

   Controls Squid's NTLM ``keep_alive`` setting.
   If you set the variable to ``yes``,
   Squid configures the setting as ``on``.
   If you leave the variable unset or set it to ``no``,
   Squid configures the setting as ``off``.

   For information about proxy authentication,
   see :ref:`system-administration-web-proxy-authentication`.

   :Default value: not set, equivalent to ``no``
   :Possible values: ``yes``, ``no``, not set
   :Type: boolean


.. envvar:: squid/webports

   Specifies the destination ports to which Squid may forward client requests.
   Separate multiple port numbers with a single space.
   Don't add spaces before the first entry or after the last entry.

   If you leave the variable unset,
   Squid permits destination ports ``80``, ``443``, and ``21``.

   For information about configuring permitted ports,
   see :ref:`system-administration-web-proxy-ports-permitted`.

   :Default value: not set, equivalent to ``80 443 21``
   :Type: list

.. envvar:: ssl/validity/host

   Stores the expiry date of the local host certificate.
   A daily cron job on each Nubus for UCS system updates this value
   after checking the host certificate.
   The value is the number of days elapsed since 1970-01-01.

   .. note::

      Nubus for UCS sets this variable automatically.
      Don't change it manually.

   For information about monitoring certificate expiry,
   see :ref:`domain-infrastructure-tls-monitoring`.

   :Default value: not set
   :Type: integer (days since 1970-01-01)


.. envvar:: ssl/validity/root

   Stores the expiry date of the root certificate.
   A daily cron job on each Nubus for UCS system updates this value
   after checking the root certificate.
   The value is the number of days elapsed since 1970-01-01.

   .. note::

      Nubus for UCS sets this variable automatically.
      Don't change it manually.

   For information about monitoring certificate expiry,
   see :ref:`domain-infrastructure-tls-monitoring`.

   :Default value: not set
   :Type: integer (days since 1970-01-01)


.. envvar:: ssl/validity/warning

   Sets the warning threshold in days for root certificate expiry.
   When the root certificate expires within the configured number of days,
   the *Management UI* displays a warning.
   The Nagios plugin also uses this threshold for its certificate validity check.

   For information about monitoring certificate expiry,
   see :ref:`domain-infrastructure-tls-monitoring`.

   :Default value: ``30``
   :Type: integer


.. envvar:: system/stats

   Controls whether the system regularly logs system statistics
   to :file:`/var/log/univention/system-stats.log`.
   The logged data includes information such as active processes,
   free disk space, free memory, uptime, and active Samba connections.

   Configure the interval with
   :envvar:`system/stats/cron`.

   For information about system status logging,
   see :ref:`system-administration-diagnostics-cli`.

   :Default value: ``yes``
   :Possible values: ``yes``, ``no``
   :Type: boolean


.. envvar:: system/stats/cron

   Specifies the interval
   for collecting system statistics in cron syntax.

   For information about system status logging,
   see :ref:`system-administration-diagnostics-cli`.

   :Default value: ``0,30 * * * *``
   :Type: cron


.. envvar:: timeserver

   Specifies an external NTP server
   that the system uses as a time source.
   In a Nubus for UCS domain,
   the Primary Directory Node usually acts as the default time server.

   Additional external time sources can be configured with
   :envvar:`timeserver2` and :envvar:`timeserver3`.

   For information about time synchronization,
   see :ref:`system-administration-time-zone-synchronization`.

   :Default value: not set
   :Type: string


.. envvar:: timeserver2

   Specifies a second external NTP server
   that the system uses as a time source.

   For details about external time sources,
   see :envvar:`timeserver`.

   :Default value: not set
   :Type: string


.. envvar:: timeserver3

   Specifies a third external NTP server
   that the system uses as a time source.

   For details about external time sources,
   see :envvar:`timeserver`.

   :Default value: not set
   :Type: string

.. envvar:: ucs/web/theme

   Specifies the name of the theme to apply to all web interfaces
   such as the login page, the portal, and the *Management UI*.
   The value corresponds to a CSS file of the same name
   in the folder :file:`/usr/share/univention-web/themes/`.

   For information about switching between themes, creating custom themes,
   and applying changes, see :ref:`management-interface-theming`.

   :Default value: ``dark``
   :Type: string
   :Possible values: ``light``, ``dark``, or custom theme names


.. envvar:: umc/http/processes

   Defines the number of *UMC Server* processes
   that Nubus for UCS starts in parallel.

   :Default value: ``1``
   :Type: Unsigned integer


.. envvar:: umc/http/session/timeout

   The web browser automatically closes the browser session
   after the defined time period in seconds.
   A new session requires a new sign-in

   :Default value: ``300``
   :Type: Unsigned integer


.. envvar:: umc/oidc/issuer

   Defines the OpenID provider issuer of this relying party entry.

   :Default value: not set
   :Type: string


.. envvar:: umc/oidc/rp/server

   Defines the fully qualified domain name of the relying party for the *UMC Server*.
   If the variable is unset,
   Nubus for UCS uses the fully qualified domain name of the UCS system and all IP addresses.

   :Default value: not set
   :Type: string


.. envvar:: umc/web/oidc/enabled

   If activated, the *UMC Server* tries the sign-in
   through OpenID Connect single sign-on
   before using a regular sign-in.

   :Default value: ``true``
   :Type: boolean


.. envvar:: umc/web/sso/enabled

   If activated, the *UMC Server* tries the sign-in
   through SAML single sign-on
   before using a regular sign-in.

   :Default value: not set
   :Type: boolean
