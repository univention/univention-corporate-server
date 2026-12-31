.. SPDX-FileCopyrightText: 2026-2027 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _da-migration-guardian:

*******************************************
Migrate from the local guardian to Guardian
*******************************************

So far, UDM has evaluated the permissions of delegative administration
with the *local guardian*, a component inside UDM.
With UCS 5.2-8, UDM can use *Guardian* instead,
which is a central policy decision point based on Cerbos.
Other services can use Guardian with the same roles
and get the same authorization decisions.
For information about Guardian,
see :external+uv-ucs-operation:ref:`iam-authorization-engine`
in :cite:t:`uv-ucs-operation`.

.. important::

   With UCS 5.2-8, Guardian is available as an experimental feature.
   Its behavior, the role definition format, and the configuration
   may still change.

.. warning::

   The local guardian is deprecated.
   UCS 5.3-0 no longer supports it.
   After the update to UCS 5.3-0,
   delegative administration with the local guardian stops working.

   Use UCS 5.2-8 to test Guardian and to migrate your environment.
   If you encounter problems during or after the migration,
   give feedback as described in :ref:`da-feedback`.
   Your feedback helps Univention to resolve the problems before UCS 5.3-0.

This section describes how to switch an existing environment
from the local guardian to Guardian:

#. :ref:`da-migration-guardian-before`
#. :ref:`da-migration-guardian-install`
#. :ref:`da-migration-guardian-custom-roles`
#. :ref:`da-migration-guardian-generate`
#. :ref:`da-migration-guardian-switch`
#. :ref:`da-migration-guardian-verify`

.. _da-migration-guardian-before:

Before you begin
================

Role assignments don't change.
The roles in the ``guardianRoles`` property of user objects
and in the ``guardianMemberRoles`` property of group objects
keep their names and contexts,
for example ``udm:default-roles:organizational-unit-admin&udm:contexts:position=ou=bremen,${ldap_base}``.
You don't need to modify user or group objects.

The role assignments only stay unchanged
for the migration to Guardian with UCS 5.2-8.
The way you assign roles to users and groups
will change with or after UCS 5.3-0.
The documentation of that release will describe the necessary changes.

Make sure that your environment meets the following requirements:

* The |UCSPRIMARYDN| and every |UCSBACKUPDN|
  run UCS 5.2-8 or later with the latest errata updates.

* You have a backup of your role definition files,
  for example :file:`/etc/custom-udm-roles.policy`.

.. important::

   Test the migration in a test environment first.
   The evaluation of some rules differs
   between the local guardian and Guardian.
   For details, see :ref:`da-migration-guardian-differences`.

.. _da-migration-guardian-install:

Install Guardian
================

Install the package :program:`univention-guardian-server` on the |UCSPRIMARYDN|
and on every |UCSBACKUPDN|,
as shown in :numref:`da-migration-guardian-install-listing`.

.. code-block:: console
   :caption: Install Guardian
   :name: da-migration-guardian-install-listing

   $ univention-install univention-guardian-server

On each of these systems,
UDM sends its authorization requests to Guardian on the same system.

.. _da-migration-guardian-custom-roles:

Migrate custom roles
====================

The role definition format doesn't change.
For details about the format, see :ref:`da-concepts-role-definition`.
The update to UCS 5.2-8 installs the default roles
in :file:`udm-default-authorization-roles.policy`.
You only need to migrate your own role definition files.

To migrate your role definition files,
copy them to the directory :file:`/usr/share/univention-directory-manager-modules/policies/`
on the |UCSPRIMARYDN|.
The command :command:`univention-udm-authorization-policies` reads every file
with the extension :file:`.policy` from this directory,
see :ref:`da-config-guardian-policies`.

.. important::

   For the role ``udm:default-roles:domain-administrator``,
   Guardian grants all permissions on all UDM objects.
   Rules for this role in role definition files have no effect,
   so you can't restrict or extend the role.

.. _da-migration-guardian-generate:

Generate the policies
=====================

Test your role definition files
and generate the policies of Guardian from them.
Run the commands only on the |UCSPRIMARYDN|.
For the commands and details,
see :ref:`da-config-guardian-policies`.

.. _da-migration-guardian-switch:

Switch UDM to Guardian
======================

To let UDM use Guardian instead of the local guardian,
run the commands in :numref:`da-migration-guardian-switch-listing`
on the |UCSPRIMARYDN| and on every |UCSBACKUPDN|.

.. code-block:: console
   :caption: Switch UDM to Guardian
   :name: da-migration-guardian-switch-listing

   $ ucr set directory/manager/delegative-administration/guardian=true
   $ systemctl restart univention-management-console-server univention-directory-manager-rest

.. TODO: register the UCR variable directory/manager/delegative-administration/guardian
   in the UCR variable descriptions.

.. _da-migration-guardian-verify:

Verify the migration
====================

#. Sign in to *UMC* as a user with a delegated role,
   for example an organizational unit administrator,
   and check that the user can manage the objects in their subtree
   and no objects outside of it.

#. Optionally, check the decisions of Guardian in its log.
   To log its decisions, Guardian needs the audit log.
   Enable the audit log
   as shown in :numref:`da-migration-guardian-verify-enable-listing`.

   .. code-block:: console
      :caption: Enable the audit log of Guardian
      :name: da-migration-guardian-verify-enable-listing

      $ ucr set guardian/cerbos/audit-logging/enabled=true

   Repeat the actions of the delegated user
   and view the log,
   as shown in :numref:`da-migration-guardian-verify-listing`.
   For every request from UDM,
   the log shows the principal, the object,
   the requested actions, and the decision.

   .. code-block:: console
      :caption: Show the decisions of Guardian
      :name: da-migration-guardian-verify-listing

      $ journalctl -u univention-guardian-server.service --since "10 min ago"

#. If you enabled the audit log in the previous step,
   disable it again,
   as shown in :numref:`da-migration-guardian-verify-disable-listing`.
   The audit log contains the properties of every object that UDM checks.

   .. code-block:: console
      :caption: Disable the audit log of Guardian
      :name: da-migration-guardian-verify-disable-listing

      $ ucr set guardian/cerbos/audit-logging/enabled=false

.. _da-migration-guardian-differences:

Differences from the local guardian
===================================

* For users with a delegated role,
  searches start from the LDAP base.
  The search returns only objects within the scope of the role.

* For every role, Guardian denies actions
  that a UDM module doesn't support,
  for example removing the LDAP base.

* Guardian also applies the permissions ``none``, ``readonly``, and ``writeonly``
  if a rule grants them with the wildcard ``*``,
  for example ``grant properties="*" permission="readonly"``.
  The local guardian ignores such rules.
  Before you switch,
  check your role definition files for such rules,
  because with Guardian they restrict access.
  For details, see :ref:`da-concepts-priorities`.
