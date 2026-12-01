.. SPDX-FileCopyrightText: 2025-2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _da-troubleshooting:

***************
Troubleshooting
***************

When you encounter problems or errors,
consult the following files:

:file:`/var/log/univention/management-console-server.log`
   Contains log information for the UMC server.

:file:`/var/log/univention/management-console-module-udm.log`
   Contains log information for the UMC user and group management modules.

:file:`/var/log/univention/directory-manager-rest.log`
   Contains log information for the UDM HTTP REST API.

You may also want to increase the log level for the UMC server, module process and UDM HTTP REST API
as shown in :numref:`da-troubleshooting-log-level-listing`.

.. code-block:: console
   :caption: Increase log levels
   :name: da-troubleshooting-log-level-listing

   $ ucr set \
     umc/server/debug/level='4' \
     umc/module/debug/level='4' \
     directory/manager/rest/debug/level='4'
   $ systemctl restart \
     univention-management-console-server \
     univention-directory-manager-rest

.. _da-troubleshooting-guardian:

Guardian
========

If you use Guardian,
check the following:

#. Check that Guardian runs on the system,
   as shown in :numref:`da-troubleshooting-guardian-status-listing`.

   .. code-block:: console
      :caption: Show the status of Guardian
      :name: da-troubleshooting-guardian-status-listing

      $ systemctl status univention-guardian-server

#. Check that UDM uses Guardian.
   The variable :envvar:`directory/manager/delegative-administration/guardian`
   must have the value ``true``.

#. Check that the generated policies match your role definition files
   and pass their tests.
   On the |UCSPRIMARYDN|,
   test, generate, and register the policies again,
   as shown in :numref:`da-config-guardian-policies-listing`.
   :command:`univention-configure-udm-authorization`
   reports syntax errors in role definition files
   and failing tests.

#. Check that the system installed the policy bundle.
   The listener module ``cerbos-policies`` logs
   whether it installed or rejected the bundle,
   as shown in :numref:`da-troubleshooting-guardian-bundle-listing`.
   It rejects a bundle that doesn't compile
   and keeps the previous policies.

   .. code-block:: console
      :caption: Check the installation of the policy bundle
      :name: da-troubleshooting-guardian-bundle-listing

      $ grep cerbos-policies /var/log/univention/listener.log

#. Check the authorization decisions of Guardian in its audit log.
   Enable the audit log,
   repeat the actions that cause the problem,
   and view the log,
   as shown in :numref:`da-troubleshooting-guardian-audit-listing`.
   For every request from UDM,
   the log shows the principal, the object,
   the requested actions, and the decision.

   .. code-block:: console
      :caption: Show the authorization decisions of Guardian
      :name: da-troubleshooting-guardian-audit-listing

      $ ucr set guardian/cerbos/audit-logging/enabled=true
      $ journalctl -u univention-guardian-server.service --since "10 min ago"

   The audit log contains the properties of every object that UDM checks.
   Disable it again after troubleshooting,
   as shown in :numref:`da-troubleshooting-guardian-audit-disable-listing`.

   .. code-block:: console
      :caption: Disable the audit log of Guardian
      :name: da-troubleshooting-guardian-audit-disable-listing

      $ ucr set guardian/cerbos/audit-logging/enabled=false

For more details in the log of Guardian,
increase its log level with :envvar:`guardian/cerbos/log-level`.

.. seealso::

   :external+uv-ucs-operation:ref:`iam-authorization-engine-troubleshooting`
      in :cite:t:`uv-ucs-operation`
      for information about the logs of Guardian
      and common causes of problems.
