.. SPDX-FileCopyrightText: 2021 - 2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _system-administration-mail-client:

Mail client configuration
=========================

Univention recommends IMAP for connecting a mail client to the mail server in Nubus for UCS.
For SMTP, which sends mail, and IMAP, which receives and synchronizes mail,
*STARTTLS* switches to a TLS-secured connection after an initial negotiation phase.
Univention recommends using the *Password (plain text)* authentication method
in combination with *STARTTLS* for both connections.
The authentication method may have a different name depending on the mail client.
In Mozilla Thunderbird, it's called *Normal password*.

To configure your mail client, you need an installed mail server
and a user account with a primary email address and password.
For mail server installation, see :ref:`system-administration-mail-install`.

Use the server addresses provided for your environment.
For both connections, use your primary email address as the username
and your user account password.
The Mozilla Thunderbird example in :numref:`system-administration-mail-client-figure`
uses IMAP on port 143 for incoming mail and SMTP on port 587 for outgoing mail.
Both connections use *STARTTLS* and password authentication.
The server address and email address in the example are example values;
use the values for your environment instead.

To verify the configuration, send an email to your own address
and check that your mail client receives it.

.. _system-administration-mail-client-figure:

.. figure:: /images/thunderbird.*
   :alt: Example mail account settings in Mozilla Thunderbird.

   Setup of Mozilla Thunderbird
