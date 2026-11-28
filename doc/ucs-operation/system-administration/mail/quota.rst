.. SPDX-FileCopyrightText: 2021 - 2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _system-administration-mail-quota:

Mail quota
==========

You can limit the size of users' mailboxes with a mail quota.
When a mailbox reaches its quota,
the mail server stops accepting emails for it
until the user deletes messages from their account.

To set the quota for a user, follow these steps:

#. In the *Management UI*, open the *Users* module.

#. Select the user account and choose :guilabel:`Edit`.

#. Open :menuselection:`Advanced settings --> Mail`.

#. In the *Advanced settings* group,
   enter the limit in megabytes in the :guilabel:`Mail quota (MB)` field.
   The default value is ``0``,
   which means that the mailbox has no limit.

#. Click :guilabel:`Save`.

You can use the multi-edit mode of management modules
to assign a quota to multiple users at one time.
For information about multi-edit mode,
see :external+uv-nubus-manual:ref:`nubus-ui-management-modules-operations-edit`
in :cite:t:`uv-nubus-manual`.

You can configure a warning email
for when a mailbox reaches a specified percentage of its quota.
The warning informs the user that their mailbox is almost full.
You can configure the threshold, subject, and message text.

To configure a warning threshold and its message text,
set a :term:`UCR variable` using the following pattern:
:samp:`mail/dovecot/quota/warning/text/{PERCENT}={TEXT}`.

``PERCENT``
   is the threshold as a number from ``0`` to ``100``
   without the percent sign.

``TEXT``
   is the content of the warning email.
   If the text contains ``$PERCENT``,
   the warning script replaces its first occurrence
   with the configured threshold.

The UCR variable :envvar:`mail/dovecot/quota/warning/subject`
specifies the email subject.
For information about setting UCR variables,
see :ref:`system-administration-ucr-command-line-set`.

During installation, the mail server package configures a subject
and two warning message texts:

:envvar:`mail/dovecot/quota/warning/subject`:
   ``Quota-Warning``

:envvar:`mail/dovecot/quota/warning/text/80`:
   ``Your mailbox is filled to over $PERCENT%.``

:envvar:`mail/dovecot/quota/warning/text/95`:
   ``Attention: Your mailbox is already filled to over $PERCENT%. Please delete some messages or contact your administrator.``
