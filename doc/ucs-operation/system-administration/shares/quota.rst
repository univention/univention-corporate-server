.. SPDX-FileCopyrightText: 2021 - 2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _system-administration-shares-quota:

File system quota
=================

Nubus for UCS lets you limit the storage space available to a user on a partition.
You can set a storage space limit, for example, 500 MB per user,
or a maximum number of files without a defined size limit.

There are two types of limits:

Hard limit
   The *hard limit* is the maximum amount of storage space
   or the maximum number of inodes a user can use.
   Users can't exceed this limit.

Soft limit
   The *soft limit* must be smaller than the hard limit.
   Users can exceed the soft limit for a grace period,
   as long as they remain within the hard limit.
   Administrators can configure the grace period for each file system.
   Once the grace period has elapsed,
   the file system enforces the soft limit as a hard limit.
   Users who access a file system with an exceeded quota using CIFS receive a warning.
   The soft limit determines the warning threshold.

A quota value of ``0`` means an unlimited quota.

You can define quotas in the management module :guilabel:`Filesystem quotas`
or through a policy for shares.
For more information, see :ref:`system-administration-shares-quota-policy`.

You can use file system quotas only on partitions with the ``ext4`` or ``XFS`` file system.
Before you configure quotas, activate them for each partition.
For more information, see :ref:`system-administration-shares-quota-activate`.

.. _system-administration-shares-quota-activate:

Activate file system quotas
---------------------------

The management module :guilabel:`Filesystem quotas` lists partitions
where you can set up quotas.

To activate quotas for a partition, you need domain administrator permissions.
Follow these steps:

#. Open the management module :guilabel:`Filesystem quotas`.

#. Select the partition and choose :guilabel:`Activate`.

#. Confirm the activation with :guilabel:`OK`.

#. If you activated quotas on an ``XFS`` root partition,
   restart the system.

After activation and any required restart,
check the quota status in the :guilabel:`Quota` column.
For an overview of the module, see :numref:`system-administration-shares-quota-figure`.

To deactivate quotas for a partition,
select the partition and choose :guilabel:`Deactivate`.

.. _system-administration-shares-quota-figure:

.. figure:: /images/quota-overview.*
   :alt: Overview of partitions with mount points, quota status, size, and free space.

   The management module *File system quotas*

.. _system-administration-shares-quota-policy:

Configure file system quotas
----------------------------

A share policy sets default quota values for all users.
The management module :guilabel:`Filesystem quotas` lets you set quota values
for individual users.
For more information about policies,
see :external+uv-nubus-manual:ref:`nubus-domain-policies`
in :cite:t:`uv-nubus-manual`.

To configure quotas for a user, follow these steps:

#. Open the management module :guilabel:`Filesystem quotas`.

#. Select a partition with quotas activated and choose :guilabel:`Configure`.

#. Choose :guilabel:`Add`.

#. Enter the user in the :guilabel:`User` field.

#. Enter the soft and hard limits for data size in MB and for files.

#. Choose :guilabel:`Save changes`.

In the partition view, verify that the list shows the user
and the quota limits that you entered.

A *User quota* share policy sets quota values for all users of a share.
You can't set different quota limits for individual users within one policy.
For information about creating and assigning policies, see
:external+uv-nubus-manual:ref:`nubus-domain-policies-create` and
:external+uv-nubus-manual:ref:`nubus-domain-policies-assign`
in :cite:t:`uv-nubus-manual`.

By default, the system doesn't overwrite existing quota limits
when it evaluates a quota policy.
If all four quota limits are ``0``,
the system treats the quota as unset and can apply the policy values.

To reapply policy values during quota evaluation,
activate :guilabel:`Reapply settings on every login` in the quota policy.
You can find this option in :guilabel:`General user quota settings`
on the :guilabel:`General` page.

You can use quota policies only on partitions where you activated quota support.
For more information, see :ref:`system-administration-shares-quota-activate`.

.. note::

   File system quotas apply to the entire partition,
   even when you define quota policies for individual shares.

   For example, three shares on a server can use the separate :file:`/var/` partition
   and have three different quota policies.
   In this case, the most restrictive settings apply to the entire partition.

   If you need different quotas,
   distribute the data across separate partitions.

.. _system-administration-shares-quota-evaluation:

Quota evaluation during sign-in
-------------------------------

During PAM session setup, for example, when a user signs in,
the :command:`univention-user-quota` tool can evaluate and apply
quota settings defined in the *Management UI*.
The tool doesn't apply quotas for users with a UID below 1000.

If you don't need quota evaluation,
set the :term:`UCR variable` :envvar:`quota/userdefault` to ``no``
on the system where the quota applies.
This setting doesn't remove existing file system quotas.
For information about setting UCR variables, see
:ref:`system-administration-ucr-command-line-set`.

To log quota activation, set the UCR variable :envvar:`quota/logfile`
to the filename for the log.

.. _system-administration-shares-quota-status:

View quota status
-----------------

To view the quota report, run the command in
:numref:`system-administration-shares-quota-repquota-listing` as ``root``.

.. code-block:: console
   :caption: View the quota report
   :name: system-administration-shares-quota-repquota-listing

   $ repquota -vCa

For an example of the command output, see
:numref:`system-administration-shares-quota-repquota-output`.

Signed-in users can use the :command:`quota -v` command
to view their quota limits and current usage.
For more information, run :command:`man repquota` or :command:`man quota`
to read the respective manual page.

.. code-block:: console
   :caption: Example quota report
   :name: system-administration-shares-quota-repquota-output

   *** Report for user quotas on device /dev/vdb1
   Block grace time: 7days; Inode grace time: 7days
                           Block limits                File limits
   User            used    soft    hard  grace    used  soft  hard  grace
   ----------------------------------------------------------------------
   root            --      20       0       0              2     0     0
   Administrator   --       0       0  102400              0     0     0
   user01          --  234472 2048000 4096000              2     0     0
   user02          --       0 2048000 4096000              0     0     0

   Statistics:
   Total blocks: 8
   Data blocks: 1
   Entries: 4
   Used average: 4.000000
