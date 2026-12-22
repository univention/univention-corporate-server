.. SPDX-FileCopyrightText: 2021 - 2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _system-administration-shares:

File shares
===========

Nubus for UCS supports the central management of directory shares.
A Domain Administrator creates a share using the management module :guilabel:`Shares`
and selects the host for the share.
Domain replication distributes the directory change to the listener on the host,
where listener modules update the NFS or Samba configuration for the share.
For information about the available hosts and other settings,
see :external+uv-nubus-manual:ref:`nubus-domain-shares`
in :cite:t:`uv-nubus-manual`.

Clients can access shares using CIFS, NFS, or both.
Windows and Linux clients support CIFS.
NFS support is primarily available on Linux and Unix clients.
Clients can mount NFS shares managed in the management module using NFSv3 or NFSv4.

If you delete a file share on a server,
the shared files remain in the directory.

To use access control lists (ACLs) on a share,
the underlying Linux file system must support POSIX ACLs.
In Nubus for UCS, the file systems ``ext4`` and ``XFS`` support POSIX ACLs.
The Samba configuration also allows storing DOS file attributes
in extended attributes of the Unix file system.
To use extended attributes, mount the partition with the mount option ``user_xattr``.

.. toctree::

   access-rights
   quota
   msdfs
