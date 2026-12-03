.. SPDX-FileCopyrightText: 2021-2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

############################################################################################
Release notes for the installation and update of Univention Corporate Server (UCS) |release|
############################################################################################

Publication date of UCS |release|: 2027-01-01

.. _relnotes-highlights:

******************
Release highlights
******************

|UCSUCS| |release| is available.
It includes feature improvements, extensions, and bug fixes.
The following overview highlights the most important changes:

*

.. _relnotes-update:

**********************
Notes about the update
**********************

Before updating,
test the update in a separate test environment
that's identical to your production environment.
Run the update in a maintenance window,
because some services in the domain can be unavailable temporarily.

The update can take anywhere from 30 minutes to several hours,
depending on system performance, network connection, and installed software.
For large environments,
consult :cite:t:`ucs-performance-guide`.

.. _relnotes-sequence:

Updating multiple UCS systems
=============================

In environments with multiple UCS systems,
follow the update sequence described later.

.. _relnotes-breaking-changes:

Breaking changes
================

.. _relnotes-update-deactivated-accounts:

Password authentication for deactivated accounts
------------------------------------------------

As of UCS |release|,
deactivating a user account no longer invalidates its password hash.
UCS enforces account deactivation during an LDAP bind.
A server-side check rejects deactivated accounts.

.. warning::

   Services that use password-lookup mode can still authenticate deactivated accounts.
   To prevent access, update their authentication configuration.

The following UCS-supported services and apps aren't affected
and require no operator changes:

* Services that authenticate through an LDAP bind.
* Services that use token- or OIDC-based authentication.
* OX App Suite on UCS.
* Standard UCS mail services.

Password-lookup services read the ``userPassword`` hash
and verify it locally instead of performing a user bind.
For example, Dovecot uses password-lookup mode
without ``auth_bind = yes``.

If you operate a service that uses password-lookup mode,
do one of the following:

#. Switch to LDAP bind authentication.
   For example for Dovecot, set ``auth_bind = yes``.

#. Update the LDAP lookup filter to exclude deactivated accounts,
   for example, by using
   ``(!(krb5KDCFlags:1.2.840.113556.1.4.803:=128))``.

UDM
---
* UDM syntax extensions are now loaded in an isolated namespace,
  preventing extensions from overwriting names used by other syntax extensions.
  Syntax extension files now must import the modules and syntax classes they
  use instead of relying on names implicitly available in ``univention.admin.syntax``.

* Extended attributes are no longer copied when their ``copyable`` property
  is unset or disabled. This prevents LDAP operational attributes such as
  ``createTimestamp`` from being written when copying users or groups.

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
installing Debian after UCS 5.0
prevents UCS from booting.

For more information,
refer to :uv:kb:`17768`.

.. _relnotes-prepare:

******************
Prepare for update
******************

This section covers important considerations before you update.

.. _relnotes-sufficient-disc-space:

Sufficient disk space
=====================

Ensure you have sufficient disk space available for the update.
A standard installation requires a minimum of 6 to 10 GB.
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
take steps to ensure it continues if the connection is interrupted.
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
that could prevent a successful update.
You can download the script before the update
and run it on the UCS system.

.. code-block:: console

   # download
   $ curl -OOf https://updates.software-univention.de/download/univention-update-checks/pre-update-checks-5.3-0{.gpg,}

   # verify and run script
   $ gpgv --verbose --keyring /etc/apt/trusted.gpg.d/univention-archive-key-ucs-53x.gpg pre-update-checks-5.3-0{.gpg,}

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


.. _relnotes-dovecot:

Custom Dovecot configuration
============================

UCS |release| updates Dovecot from version 2.3 to 2.4,
which changes the configuration format.
Before updating,
review your additional configuration files,
local UCR template changes,
and custom ``mail/dovecot/`` UCR values.
Use the `Dovecot 2.3 to 2.4 migration guide
<https://doc.dovecot.org/2.4.1/installation/upgrade/2.3-to-2.4.html>`_
to prepare any required changes.

The pre-update check lists additional ``*.conf`` and ``*.conf.ext`` files
under :file:`/etc/dovecot` that aren't supplied by UCR or packages
and blocks the update.
It doesn't validate their contents.
After reviewing the listed files and preparing their migration,
set the |UCSUCRV| :envvar:`update53/ignore_dovecot_config` to ``yes``
to allow the update.

After the update,
verify that Dovecot starts and that your customizations work.

.. _relnotes-post:

*****************************
Post processing of the update
*****************************

After the update,
run new or updated join scripts.
Use either the :guilabel:`Domain join` management module in the *Management UI*
or run :command:`univention-run-join-scripts` as ``root``.

Verify that the join scripts completed successfully.
Then restart the UCS system.

UCS |release| ships PostgreSQL 17.
The update doesn't migrate existing PostgreSQL 15 installations,
and they continue to run PostgreSQL 15.
After the update,
verify the PostgreSQL version on all UCS systems that use PostgreSQL,
for example with :command:`pg_lsclusters`.
For the recommended migration steps,
see :uv:kb:`25287`.

.. _relnotes-packages:

**************************
Notes on selected packages
**************************

The following sections cover selected packages for this update.

.. _relnotes-usage:

Collection of usage statistics
==============================

When using UCS Core Edition,
UCS collects anonymous usage statistics for |UCSUMC|.
The system logs which modules you open
to a *Matomo* instance.
These statistics help Univention
improve |UCSUMC| development
based on customer needs.

You can verify the license status through the menu entry
:menuselection:`License --> License information`
in the user menu of |UCSUMC|.
If the *License information*
lists ``UCS Core Edition`` under *License type*,
your UCS system is using UCS Core Edition.

UCS doesn't collect usage statistics
if you use an `Enterprise Subscription
<https://www.univention.com/products/prices-and-subscriptions/>`_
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

Older browsers may not display correctly or perform as expected.

.. _relnotes-changelog:

*********
Changelog
*********

You can find the changes since UCS 5.2-7 in
:external+uv-changelog-5.3-0:doc:`index`.

.. _biblio:

************
Bibliography
************

.. bibliography::
