.. SPDX-FileCopyrightText: 2021-2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

############################################################################################
Release notes for the installation and update of Univention Corporate Server (UCS) |release|
############################################################################################

Publication date of UCS |release|: 2026-12-15

.. _relnotes-highlights:

******************
Release highlights
******************

|UCSUCS| |release| is available.
It includes feature improvements, extensions, and bug fixes.
The following overview highlights the most important changes:

Passkey support as an alternative to passwords and OTP
   Nubus lets administrators enable passkey support in Keycloak
   and allows end users to enroll their own passkeys.
   Passkeys secure sign-in on mobile devices.
   They offer a better user experience than passwords and an OTP second factor.
   The integration ensures that the account status, such as *deactivated*,
   also applies during passkey authentication.

Support for additional Active Directory functional levels
   The Samba Active Directory Domain Controller integration of Nubus for UCS
   supports additional *functional levels* for Active Directory domains.
   This enables the in-place migration of existing Active Directory domains
   with higher functional levels to Nubus for UCS.

OX Connector with Nubus Provisioning API and new account deletion options
   The OX Connector implementations for UCS and Kubernetes now both use the Nubus *Provisioning Service*.
   This standardizes the functionality, behavior, and documentation for both platforms
   and brings the additional flexibility of the *Provisioning Service* to Nubus for UCS.
   The OX Connector now also synchronizes the *deactivated* state of users to OX App Suite.
   When a user account deletion occurs in Nubus,
   a new configuration option deactivates the corresponding OX App Suite user
   instead of deleting the user.
   Keeping the deactivated account makes it easier to restore
   after an unintended user deletion.

Preview of Guardian-based delegated administration in the Management UI
   The delegated administration preview now supports processing roles and rights
   with the Univention Guardian backend,
   a flexible authorization API based on the open source solution :program:`Cerbos`.
   The implementation adds options for defining roles
   that delegate permissions in Univention Directory Manager
   and simplifies the distribution of these roles in the UCS domain.
   Administrators can start preparing their own configuration based on the preview,
   because only minor changes are likely in the stable release.

.. _relnotes-update:

**********************
Notes about the update
**********************

Before updating,
test the update in a separate test environment
that's identical to your production environment.
Run the update in a maintenance window,
because some services in the domain can be temporarily unavailable.

The update can take anywhere from 30 minutes to several hours,
depending on system performance, network connection, and installed software.
For large environments,
consult :cite:t:`ucs-performance-guide`.

.. _relnotes-update-deactivated-accounts:

Password authentication for deactivated accounts
================================================

As of UCS |release|,
deactivating a user account no longer invalidates its password hash.
Nubus for UCS enforces account deactivation during an LDAP bind.
A server-side check rejects deactivated accounts.

.. warning::

   Services that use password-lookup mode can still authenticate deactivated accounts.
   To prevent access, update their authentication configuration.

The following UCS-supported services and apps aren't affected.
They require no changes from operators:

* Services that authenticate through an LDAP bind.
* Services that use token- or OIDC-based authentication.
* OX App Suite on Nubus for UCS.
* Standard Nubus for UCS email services.

Password-lookup services read the ``userPassword`` hash
and verify it locally instead of performing a user bind.
For example, Dovecot uses password-lookup mode
without ``auth_bind = yes``.

If you operate a service that uses password-lookup mode,
do one of the following:

A. Switch to LDAP bind authentication.
   For example, for Dovecot, set ``auth_bind = yes``.

B. Update the LDAP lookup filter to exclude deactivated accounts,
   for example, by using
   ``(!(krb5KDCFlags:1.2.840.113556.1.4.803:=128))``.

.. _relnotes-update-memberof:

Update of the ``memberOf`` attribute
====================================

Before UCS 5.2-0,
the ``memberOf`` overlay of the OpenLDAP server was optional.
On systems that ran without the overlay,
existing LDAP objects never received the ``memberOf`` attribute,
even after the overlay became active.

After the update,
the updater runs :command:`univention-update-memberof`
on the |UCSPRIMARYDN|, |UCSBACKUPDN|, and |UCSREPLICADN|.
The script compares the members of each group
with their ``memberOf`` values in the local LDAP database
and updates only the groups with missing values.
On the |UCSPRIMARYDN|,
each updated group creates a listener transaction,
which all systems in the domain process.

In an environment with about 20,000 groups and 200,000 user objects,
this step can take up to 30 minutes.
To skip it,
set the |UCSUCRV| :envvar:`update52/skip/update_memberof` to ``true``
before you start the update.
You can then run the script manually at any time after the update:

.. code-block:: console

   $ /usr/share/univention-ldap-overlay-memberof/univention-update-memberof

To only list the group members with missing ``memberOf`` values,
run the script with the option ``--check``.
The script then changes nothing
and exits with a non-zero status if it finds missing values.
If groups change while the check runs,
it can report memberships that are being changed.

.. warning::

   If the update shows the warning
   ``univention-update-memberof failed``,
   read :file:`/var/log/univention/updater.log`,
   fix the cause,
   and run the script manually using the command shown earlier in this section.

.. _relnotes-sequence:

Update multiple UCS systems
===========================

In environments with multiple UCS systems,
the |UCSPRIMARYDN| must always be the first system in the update order
during a release update.

For more information about planning updates in multi-server environments,
see :external+uv-ucs-operation:ref:`lifecycle-update-strategies-multiple-systems-environments`
in :cite:t:`uv-ucs-operation`.

.. _relnotes-bootloader:

********************************************************
Simultaneous operation of UCS and Debian on UEFI systems
********************************************************

Simultaneous operation of UCS and Debian GNU/Linux on UEFI systems
isn't supported in UCS 5.0 and later.

The GRUB boot loader of |UCSUCS| uses the same configuration files as Debian.
If Debian is already installed,
UCS can't boot after you install or update to UCS 5.0.
Conversely,
installing Debian after you install UCS 5.0
prevents UCS from booting.

For more information,
refer to :uv:kb:`17768`.

.. _relnotes-prepare:

*********************
Prepare for an update
*********************

This section describes what to consider before you update.

.. _relnotes-sufficient-disc-space:

Sufficient disk space
=====================

Ensure you have enough disk space for the update.
A standard installation requires 6 to 10 GB.
The update process requires an additional 1 to 2 GB
to download and install packages,
depending on your existing installation size.

.. _relnotes-console-for-update:

Console usage for update
========================

Sign in to the system's local console as ``root``
and run the update.
Alternatively,
you can run the update using |UCSUMC|.

If you run the update over a network connection,
take steps to ensure that the update continues if a network interruption occurs.
Network interruptions can cancel the update,
which severely affects the system.

Use tools such as :command:`tmux`, :command:`screen`, or :command:`at`
to keep the update running through network interruptions.
All UCS system roles have these tools installed by default.

.. _relnotes-pre-update-checks:

Script to check for known update issues
=======================================

Univention provides a script
that checks for problems
that can prevent a successful update.
You can download the script before the update
and run it on the UCS system.

.. code-block:: console

   # download
   $ curl -OOf https://updates.software-univention.de/download/univention-update-checks/pre-update-checks-5.2-8{.gpg,}

   # verify and run script
   $ apt-key verify pre-update-checks-5.2-8{.gpg,} && bash pre-update-checks-5.2-8

   ...

   Starting pre-update checks ...

   Checking app_appliance ...                        OK
   Checking block_update_of_NT_DC ...                OK
   Checking cyrus_integration ...                    OK
   Checking disk_space ...                           OK
   Checking hold_packages ...                        OK
   Checking ldap_connection ...                      OK
   Checking ldap_schema ...                          OK
   ...


.. _relnotes-post:

*******************
Complete the update
*******************

After the update,
run new or updated join scripts.
Either use the :guilabel:`Domain join` management module in the *Management UI*
or run :command:`univention-run-join-scripts` as ``root``.

Verify that the join scripts completed successfully.
Then restart the Nubus for UCS system.

.. _relnotes-packages:

**************************
Notes on selected packages
**************************

The following sections describe selected packages in this update.

.. _relnotes-usage:

Collection of usage statistics
==============================

When you use UCS Core Edition,
UCS collects anonymous usage statistics for |UCSUMC| (Management UI).
The system logs which modules you open
to a *Matomo* instance.
These statistics help Univention develop |UCSUMC| based on customer needs.

You can verify the license status through the menu entry
:menuselection:`License --> License information`
in the user menu of |UCSUMC|.
If the *License information* dialog
lists ``UCS Core Edition`` under *License type*,
your UCS system is using UCS Core Edition.

Nubus for UCS doesn't collect usage statistics
if you use an `Enterprise Subscription <https://www.univention.com/products/prices-and-subscriptions/>`_
license such as *UCS Base Subscription* or *UCS Standard Subscription*.

To deactivate usage statistics collection,
set the |UCSUCRV| :envvar:`umc/web/piwik` to ``false``.

.. _relnotes-browsers:

Recommended browsers for |UCSUMC|
=================================

|UCSUMC| uses JavaScript and CSS features to display the web interface.
Your web browser must support cookies.
|UCSUMC| requires one of the following browsers:

* Chrome version 131 and later

* Firefox version 128 and later

* Safari and Safari Mobile version 18 and later

* Microsoft Edge version 128 and later

Older browsers can display the web interface incorrectly.
They can also cause features to malfunction.

.. _relnotes-changelog:

*********
Changelog
*********

You can find the changes since UCS 5.2-7 in
:external+uv-changelog-5.2-8:doc:`index`.

.. _biblio:

************
Bibliography
************

.. bibliography::
