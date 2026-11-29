.. SPDX-FileCopyrightText: 2021 - 2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _system-administration-mail-spam:

Spam detection and filtering
============================

Spam is undesirable and unsolicited email.
Nubus for UCS uses :program:`SpamAssassin` and :program:`Postgrey` to identify spam automatically.
:program:`SpamAssassin` uses heuristics based on an email's origin, form, and content
to determine whether the email is spam.
:program:`Postgrey` is a policy server for :program:`Postfix` that implements gray listing.
Gray listing temporarily denies the first delivery attempt from an external mail server.
Spam senders' mail servers usually don't retry delivery,
while legitimate servers do.
The packages :program:`univention-spamassassin`
and :program:`univention-postgrey` provide this integration.

:program:`SpamAssassin` uses a point system.
A higher score indicates a higher probability that an email is spam.
:program:`SpamAssassin` awards points based on criteria such as keywords
and incorrect encodings.
By default, :program:`SpamAssassin` scans only emails up to 300 kilobytes in size.
You can change this limit with the :term:`UCR variable`
:envvar:`mail/antispam/bodysizelimit`.

Dovecot delivers emails that exceed the spam score threshold
to the *Spam* folder instead of the recipient's inbox.
You can configure the spam folder name with the UCR variable
:envvar:`mail/dovecot/folder/spam`.
A Sieve script performs the filtering.
When you create an email account,
the *Dovecot listener* uploads and activates the default Sieve script
if Sieve spam filtering is active and the spam folder has a name.

The UCR variable :envvar:`mail/antispam/requiredhits`
sets the spam score threshold in the Sieve scripts.
The default value of ``5`` generally doesn't need adjustment.
Based on your experience in the local environment,
you can set a lower value.
A lower value can cause the system to classify more legitimate emails as spam.
Changing the threshold doesn't update the Sieve scripts of existing users.

You can also use a Bayes classifier to evaluate emails.
The classifier compares incoming emails with statistical data
from previously processed emails
and uses that data to adapt its evaluation.
To train the classifier,
users can move spam emails that the system didn't identify as spam
to the *Spam* folder
and copy a selection of legitimate emails to the *Ham* folder
(:envvar:`mail/dovecot/folder/ham`).
A daily job processes the spam and ham folders
and updates a shared database with new or corrected classification data.
The daily evaluation is active by default.
You can configure it with the UCR variable
:envvar:`mail/antispam/learndaily`.

To deactivate spam filtering,
set the UCR variable :envvar:`mail/antivir/spam` to ``no``.
For information about setting and checking UCR variables on the command line,
see :ref:`system-administration-ucr-command-line`.

After changing UCR variables for spam detection,
restart the *AMaViS* and *Postfix* services.
For information about managing system services,
see :ref:`system-administration-service-management`.
