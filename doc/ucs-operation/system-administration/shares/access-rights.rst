.. SPDX-FileCopyrightText: 2021 - 2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _system-administration-shares-access-rights:

Access rights to data in shares
===============================

A domain administrator manages access permissions to files in Nubus for UCS
using users and groups.
All the file servers in the UCS domain access identical user and group data
through the LDAP directory.

Three access rights apply to each file:

* Read
* Write
* Execute

Three access rights also apply per directory:
read and write are the same.
The execute permission here refers to the permission to enter a directory.

A user and a group own each file or directory.
You can apply the three permissions to the owner, the owning group, and others.

setuid
   If an executable file has the *setuid* option,
   users can run it with the privileges of the file owner.

setgid
   If a directory has the *setgid* option,
   newly created files inherit the directory's owner group.
   Newly created subdirectories also inherit the *setgid* option.

sticky bit
   If a directory has the *sticky bit* option,
   only the file owner, the directory owner, or a privileged user
   can delete or rename a file in that directory.
   They also need the permissions required for the operation.

For Samba shares, you can allow users with write access to a file or directory
to change its permissions.
By default, the option remains deactivated.
For more information about share settings,
see :external+uv-nubus-manual:ref:`nubus-domain-shares`
in :cite:t:`uv-nubus-manual`.

When you create a directory share,
the listener sets the owner, group, and permissions of the share's root directory.
If the directory already exists, the listener also applies these settings to it.
The listener doesn't apply these settings recursively to existing contents.

Changes to permissions made directly in the file system
don't update the LDAP directory.
If you change the owner, group, or permissions in the management module
:guilabel:`Shares`,
the listener applies the changed settings to the share's root directory.
This can overwrite changes made directly in the file system.
Use the management module to manage settings for the share's root directory.
To adjust permissions on subordinate directories,
use a client such as Windows Explorer or commands on the file server.

Samba uses the special *homes* share as a template
for shares of users' home directories.
When Samba creates a home directory share from this template,
it uses the user's home directory as the path.
The share settings and the permissions on the home directory
both affect access.
