.. SPDX-FileCopyrightText: 2025-2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _da-config-reference:

*********************
Configuration options
*********************

This section describes configuration files and options
for the delegative administration of the *Directory Service* through UDM.
Where they differ,
it describes the local guardian and Guardian separately,
see :ref:`da-intro-engines`.

Default roles
=============

The following files define the default UDM roles and their rights,
like ``udm:default-roles:domain-administrator``
or ``udm:default-roles:organizational-unit-admin``.

:file:`/usr/share/univention-directory-manager-modules/policies/udm-default-authorization-roles.policy`
   Contains the default roles for Guardian.

:file:`/usr/share/univention-directory-manager-modules/udm-default-authorization-roles.policy`
   Contains the default roles for the deprecated local guardian.

.. important::

   Don't change these files.
   UCS updates overwrite them.

.. _da-config-custom-roles:

Custom roles
============

You can define your own roles in your own role definition files.
The structure of these files may change at any time.
For details about the format of these files,
see :ref:`da-concepts-role-definition`.
You can use the roles
that you define in these files,
as value for the ``guardianRoles`` property of user objects.

.. _da-config-custom-roles-guardian:

Guardian
--------

Save your role definition files with the extension :file:`.policy`
in the directory :file:`/usr/share/univention-directory-manager-modules/policies/`
on the |UCSPRIMARYDN|.

After creating or modifying these files,
test them, generate the policies of Guardian,
and register them in the LDAP directory,
as described in :ref:`da-config-guardian-policies`.

.. _da-config-custom-roles-local:

Local guardian (deprecated)
---------------------------

.. warning::

   The local guardian is deprecated.
   UCS 5.3-0 no longer supports it.
   To switch to Guardian,
   see :ref:`da-migration-guardian`.

Define your own roles
in the configuration file :file:`/etc/custom-udm-roles.policy`.
If you have multiple servers in your test environment,
you have to manually keep this file in synchronization between servers.
The file doesn't exist by default.
However, you can create this file and add custom role definitions.

After creating or modifying this file,
you have to run the command in
:numref:`da-concepts-custom-roles-activate`
to update the rules.

.. code-block:: console
   :caption: Activate custom role and rules
   :name: da-concepts-custom-roles-activate

   $ /usr/share/univention-directory-manager-tools/univention-configure-local-udm-authorization \
       --store-local create-roles \
       --config /etc/custom-udm-roles.policy

Up to UCS 5.2-7,
the command is :command:`univention-configure-udm-authorization`
with the same arguments.

.. _da-config-guardian-policies:

Guardian policies
=================

Instead of the role definition files,
Guardian evaluates its own policies.
You need to generate these policies from the role definition files
with the command :command:`univention-configure-udm-authorization`.
The command does the following:

* It reads every role definition file with the extension :file:`.policy`
  from :file:`/usr/share/univention-directory-manager-modules/policies/`.

* It reads the installed UDM modules
  to know which object types exist
  and which operations each of them supports.

* It writes the Guardian policies
  to :file:`/usr/share/univention-guardian-server/policies/udm/`
  and replaces the previous policies.

* With the option ``--register``,
  it registers the policies as the policy bundle ``udm-policies``
  in the LDAP directory.
  The listener module ``cerbos-policies`` installs the bundle
  on the |UCSPRIMARYDN| and on every |UCSBACKUPDN|
  and restarts Guardian.

Before you generate the policies,
test your role definition files
with the test suites that come with UDM.
If the tests fail,
fix your role definition files
before you generate and register the policies.

Run the commands in :numref:`da-config-guardian-policies-listing`
only on the |UCSPRIMARYDN|.
Don't run :command:`univention-configure-udm-authorization generate`
on a |UCSBACKUPDN|.
It would overwrite the policies from the policy bundle on this system.

.. code-block:: console
   :caption: Test, generate, and register the policies
   :name: da-config-guardian-policies-listing

   $ /usr/share/univention-directory-manager-tools/univention-configure-udm-authorization test
   $ /usr/share/univention-directory-manager-tools/univention-configure-udm-authorization generate --register

Run these commands again every time you change a role definition file
or install additional UDM modules,
for example with an app from the |UCSAPPC|.
You don't need to run them again for new extended attributes.

To check that the |UCSBACKUPDN| systems installed the policy bundle,
read the listener log on each of them,
as shown in :numref:`da-config-guardian-policies-check-listing`.

.. code-block:: console
   :caption: Check the installation of the policy bundle
   :name: da-config-guardian-policies-check-listing

   $ grep cerbos-policies /var/log/univention/listener.log

Options
=======

The following references show the available settings for delegative administration:

.. envvar:: directory/manager/web/delegative-administration/enabled

   Activate or deactivate delegative administration for UMC.

   Possible values:
      ``true`` or ``false``.

.. envvar:: directory/manager/rest/delegative-administration/enabled

   Activate or deactivate delegative administration for the UDM HTTP REST API.

   Possible values:
      ``true`` or ``false``.

.. envvar:: directory/manager/delegative-administration/guardian

   Select the authorization engine for UDM.
   With ``true``, UDM uses Guardian.
   With ``false`` or if the variable isn't set, UDM uses the local guardian.

   Possible values:
      ``true`` or ``false``.

.. envvar:: directory/manager/delegative-administration/cerbos/url

   URL at which UDM reaches Guardian.

   Default value:
      ``http://localhost:3592``.

.. envvar:: guardian/cerbos/audit-logging/enabled

   Activate or deactivate the audit log of Guardian.
   With ``true``, Guardian logs every authorization decision,
   including the properties of the objects that UDM checks.
   For how to view the log, see :ref:`da-troubleshooting`.

   Possible values:
      ``true`` or ``false``.
      The default value is ``false``.

.. envvar:: guardian/cerbos/log-level

   Log level of Guardian.

   Possible values:
      ``DEBUG``, ``INFO``, ``WARN``, or ``ERROR``.
      The default value is ``WARN``.

When you change one of the variables
:envvar:`guardian/cerbos/audit-logging/enabled`
or :envvar:`guardian/cerbos/log-level`,
Guardian restarts automatically.

.. seealso::

   :external+uv-ucs-operation:ref:`iam-authorization-engine-configure`
      in :cite:t:`uv-ucs-operation`
      for information about the configuration of Guardian.
