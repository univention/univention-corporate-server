.. SPDX-FileCopyrightText: 2021 - 2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _system-administration-mail-dnsbl:

DNS-based block lists for spam identification
=============================================

You can use a *DNS-based Blackhole List* (DNSBL)
or *Real-time Blackhole List* (RBL) to identify spam.
DNSBLs are lists of IP addresses that the operator believes
to be potential sources of spam.
Postfix checks the lists through DNS.
If the DNSBL lists the IP address of the sending email server,
Postfix rejects the message.
The IP address check is quick.
Postfix performs the check *before* it accepts the message.
:program:`SpamAssassin` and antivirus software perform extensive checks
of the message content only after Postfix receives the message.
Postfix has `integrated support for DNSBLs
<http://www.postfix.org/postconf.5.html#reject_rbl_client>`_.

Projects and companies provide DNSBLs on the internet.
For terms and prices, see their websites.

To use DNSBLs with Postfix, set the following :term:`UCR variable`:

:samp:`mail/postfix/smtpd/restrictions/recipient/{SEQUENCE}={RULE}`

Replace the following:

* ``SEQUENCE`` with the sequence number for the rule.
* ``RULE`` with the Postfix recipient restriction rule.

Use the variable to configure recipient restrictions with the Postfix option
``smtpd_recipient_restrictions``.
For more information, see the `Postfix setting smtpd_recipient_restrictions
<http://www.postfix.org/postconf.5.html#smtpd_recipient_restrictions>`_.
The sequence numbers determine the alphanumeric order of the rules.

.. tip::

   To list the existing ``smtpd_recipient_restrictions`` rules,
   run the command in
   :numref:`system-administration-mail-dnsbl-list-restrictions-listing`.

   .. code-block:: console
      :caption: List recipient restriction rules
      :name: system-administration-mail-dnsbl-list-restrictions-listing

      $ ucr search --brief mail/postfix/smtpd/restrictions/recipient

In an unmodified Postfix installation in Nubus for UCS,
the example in :numref:`system-administration-mail-dnsbl-add-restriction-listing`
adds the DNSBL after the default ``smtpd_recipient_restrictions`` rules.

.. code-block:: console
   :caption: Add a DNSBL restriction
   :name: system-administration-mail-dnsbl-add-restriction-listing

   $ ucr set \
      mail/postfix/smtpd/restrictions/recipient/80="reject_rbl_client ix.dnsbl_manitu.net"
