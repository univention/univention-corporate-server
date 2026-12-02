.. SPDX-FileCopyrightText: 2021 - 2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _system-administration-mail-retrieval:

Retrieve emails from external mailboxes
=======================================

Usually, the mail service in Nubus for UCS accepts email for the users of the UCS domain
directly through SMTP.
Nubus for UCS also offers optional integration of the software *Fetchmail*
for fetching emails from external POP3 or IMAP mailboxes.

To install Fetchmail, select the :program:`Fetchmail` application
in the Univention App Center and click :guilabel:`Install`.
For more information about installations through the App Center,
see :ref:`lifecycle-app-center-installation`.

By default, Fetchmail deletes fetched email from the remote server
after the transfer.
To keep the emails on the remote server,
enable the
:ref:`system-administration-retrieval-attribute-keep` option.

Fetchmail delivers emails to the inboxes of the corresponding users.
The user account with the Fetchmail configuration
must have a primary email address.
For information about configuring email addresses,
see :external+uv-nubus-manual:ref:`nubus-domain-mail-users`
in :cite:t:`uv-nubus-manual`.
Before using multi-drop configurations, read
`THE USE AND ABUSE OF MULTIDROP MAILBOXES <https://www.fetchmail.info/fetchmail-man.html#the-use-and-abuse-of-multidrop-mailboxes>`_
in the Fetchmail manual.

After installation,
open the user account in the :guilabel:`Users` management module.

* For a remote mailbox intended for one recipient,
  configure the fields on the
  :menuselection:`Advanced settings --> Remote mail retrieval (single)` tab.

* For a remote mailbox intended for multiple recipients,
  configure the fields on the
  :menuselection:`Advanced settings --> Remote mail retrieval (multi)` tab.

To save the user account,
click :guilabel:`Save`.

By default, Fetchmail checks the configured remote mailboxes every 20 minutes
while the Fetchmail service is running.
After the initial configuration of a user account,
start Fetchmail in the :guilabel:`System services` management module.
To verify retrieval and delivery,
send a test email to the remote mailbox.
After the next retrieval,
check that the test email arrived in the intended local mailbox.
You can also deactivate fetching in that module
or by setting the :term:`UCR variable` :envvar:`fetchmail/autostart` to ``false``.

These attributes apply to both retrieval modes:

.. _system-administration-retrieval-attribute-username:

Username
   The username used to connect to the email server.

.. _system-administration-retrieval-attribute-password:

Password
   The password used to connect to the email server.

.. _system-administration-retrieval-attribute-protocol:

Protocol
   The protocol that Fetchmail uses for fetching emails.
   Choose either ``IMAP`` or ``POP3``.

.. _system-administration-retrieval-attribute-remote-server:

Remote mail server
   The hostname of the email server that Fetchmail uses to fetch emails.

.. _system-administration-retrieval-attribute-ssl:

Use SSL
   This option enables encrypted mail fetching.
   The mail server must support encrypted connections.

.. _system-administration-retrieval-attribute-keep:

Keep mail on remote server
   By default, Fetchmail deletes fetched email from the remote server after
   the transfer.
   To keep the emails on the remote server, enable this option.

These attributes apply only to multi-drop retrieval:

.. _system-administration-retrieval-attribute-local-domain-name:

Local Domain Names
   A space-separated list of local domain names.
   Leave it empty to use all local domains.

.. _system-administration-retrieval-attribute-qmail:

Virtual *qmail* prefix
   Fetchmail removes the defined prefix from the local part of the email address
   found in the header specified by the
   :ref:`system-administration-retrieval-attribute-envelope` option.
   For example, if the prefix is ``example-prefix-``
   and the header contains ``example-prefix-info@remotedomain.com``,
   Fetchmail removes the prefix to obtain ``info@remotedomain.com``.

.. _system-administration-retrieval-attribute-envelope:

Envelope Header
   The name of the header that contains a copy of the envelope recipient address.
   Fetchmail uses this address to route the email.
   Examples of header names include ``X-Original-To`` and ``Delivered-To``.
   Ask the remote mail provider
   which header contains the envelope recipient address.
