.. SPDX-FileCopyrightText: 2021 - 2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _system-administration-shares-msdfs:

Microsoft Distributed File System (MSDFS)
=========================================

The Microsoft Distributed File System (MSDFS) is a distributed file system.
It lets you access shares spanning several servers and paths
as a virtual directory hierarchy.
An MSDFS reference can point to multiple alternative shares,
which can help distribute client access across servers.

Setting the *MSDFS Root* option for a share
indicates that you can use the shared directory for MSDFS.
References to other shares appear only in an MSDFS root.
For more information about share management,
see :external+uv-nubus-manual:ref:`nubus-domain-shares`
in :cite:t:`uv-nubus-manual`.

On the file server that hosts the MSDFS root share,
set the :term:`UCR variable` :envvar:`samba/enable-msdfs` to ``yes``.
For information about setting UCR variables,
see :ref:`system-administration-ucr-command-line-set`.
Then, as ``root``, run the command in
:numref:`system-administration-shares-msdfs-restart-samba-listing`
on the file server.

.. code-block:: console
   :caption: Restart Samba
   :name: system-administration-shares-msdfs-restart-samba-listing

   $ /etc/init.d/samba restart

Paths to shares and references must be lowercase.

In this example, the share :file:`fa` on server ``sa`` is the MSDFS root.
The :file:`tofb` reference points to the share :file:`fb` on server ``sb``.
The *Directory* setting of the root share specifies its path on the server.

To create the reference, run the command in
:numref:`system-administration-shares-msdfs-reference-command-listing`
in that directory.

Clients that support MSDFS display the reference as a regular directory.

.. code-block:: console
   :caption: Create an MSDFS reference
   :name: system-administration-shares-msdfs-reference-command-listing

   $ ln -s msdfs:sb\\fb tofb

.. caution::

   Only restricted user groups should have write access to root directories.
   Otherwise, users can redirect references to other shares
   and intercept or manipulate files.
   If you change the references, restart the affected clients.

   For more information about this issue, see :cite:t:`samba3-howto-chapter-20`.
