.. SPDX-FileCopyrightText: 2021 - 2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _system-administration-mail-server:

Mail server configuration
=========================

This section describes how to configure Postfix and Dovecot
for the Nubus for UCS mail service.

.. _system-administration-mail-server-restart:

Restart Postfix
---------------

Some configuration steps require a mail server restart.
To restart the Postfix mail server,
run the command in :numref:`system-administration-mail-server-restart-listing`
as the ``root`` user.

.. code-block:: console
   :caption: Restart Postfix
   :name: system-administration-mail-server-restart-listing

   $ systemctl restart postfix

.. _system-administration-mail-server-relay-host-sending:

Configure a relay server for sending email
------------------------------------------

By default, :program:`Postfix` connects directly through SMTP
to the mail server responsible for the domain
when sending email to a non-local address.

Alternatively, :program:`Postfix` can use a mail relay server.
This is a server that receives mail and handles its transport.
Administrators may have this type of mail relay server,
such as one provided by the company's headquarters or internet provider.

To set up a relay server, specify it as a fully qualified domain name (FQDN)
in the :term:`UCR variable` :envvar:`mail/relayhost`.
Run UCR commands on the command line as the ``root`` user.
For information about setting UCR variables, see :ref:`system-administration-ucr-command-line-set`.

The following examples configure a relay server:

* ``ucr set mail/relayhost="mx01.example.com"``

  The mail server delivers outgoing mail to the mail server ``mx01.example.com`` on port ``25``.

* ``ucr set mail/relayhost="mx01.example.com:587"``

  The mail server delivers outgoing mail to the mail server ``mx01.example.com`` on port ``587``.

If you enable DNS :spelling:word:`lookups`, :program:`Postfix` queries DNS for MX records
for the relay server unless you enclose the host in square brackets.
To turn off MX lookup, use the format :samp:`[{FQDN relay host}]`,
as you see in the following examples:

* ``ucr set mail/relayhost="[mx01.example.com]"``

  The mail server delivers outgoing mail to the mail server ``mx01.example.com`` on port ``25``.

* ``ucr set mail/relayhost="[mx01.example.com]:587"``

  The mail server delivers outgoing mail to the mail server ``mx01.example.com`` on port ``587``.

If the relay server requires authentication for sending,
set the UCR variable :envvar:`mail/relayauth` to ``yes``.
Create or edit the :file:`/etc/postfix/smtp_auth` file.

.. caution::

   The authentication files contain credentials.
   Before you enter the credentials,
   ensure that :file:`/etc/postfix/smtp_auth` is owned by ``root``
   and has permissions ``0600``.

   After you run :command:`postmap` as described in the following steps,
   ensure that :file:`/etc/postfix/smtp_auth.db` is owned by ``root``
   and has permissions ``0600``.

Enter the relay server FQDN, username, and password on one line
using the format :samp:`{FQDN relay host} {username}:{password}`.
The :samp:`{FQDN relay host}` entry must exactly match the value
of :envvar:`mail/relayhost`.

The following examples show entries for a relay server:

* ``mx01.example.com:587 outgoing-username@example.com:verySecretPassword``

* ``[mx01.example.com]:587 outgoing-username@example.com:verySecretPassword``

  To turn off MX lookup for the relay server,
  enclose the host in brackets in both :envvar:`mail/relayhost` and this entry.

To apply the changes in :program:`Postfix`, run the following commands:

#. Update the authentication mapping with the command in
   :numref:`system-administration-mail-relay-auth-postmap-listing`.

   .. code-block:: console
      :caption: Update the relay authentication mapping
      :name: system-administration-mail-relay-auth-postmap-listing

      $ postmap /etc/postfix/smtp_auth

#. If you changed :envvar:`mail/relayauth`,
   update the TLS policy mapping file with the command in
   :numref:`system-administration-mail-relay-tls-map-listing`.

   .. code-block:: console
      :caption: Update the relay TLS policy mapping
      :name: system-administration-mail-relay-tls-map-listing

      $ postmap /etc/postfix/tls_policy

#. If you changed :envvar:`mail/relayhost`,
   reload Postfix with the command in :numref:`system-administration-mail-relay-reload-listing`.

   .. code-block:: console
      :caption: Reload Postfix after changing the relay host
      :name: system-administration-mail-relay-reload-listing

      $ service postfix reload

.. note::

   To require TLS encryption for the relay server,
   configure an ``encrypt`` policy for it in the TLS policy map
   that :program:`Postfix` uses.
   The policy entry must match the value of :envvar:`mail/relayhost`,
   including any brackets and port.

   If :envvar:`mail/relayhost` has a value
   and you set :envvar:`mail/relayauth` to ``yes``,
   Nubus for UCS checks for an existing policy for the relay server.
   If no policy exists,
   Nubus for UCS adds an ``encrypt`` entry for the host
   to :file:`/etc/postfix/tls_policy`.

   By default, :program:`Postfix` uses the map for
   :file:`/etc/postfix/tls_policy`.
   You can configure a different map with
   :envvar:`mail/postfix/tls/policy/maps`.
   The UCR variables ``mail/postfix/tls/client/policy/*``
   configure entries in :file:`/etc/postfix/tls_policy`.

.. seealso::

   The `postconf(5) <https://manpages.debian.org/bookworm/postfix/postconf.5.en.html>`_ manual page documents the
   `relayhost <https://manpages.debian.org/bookworm/postfix/postconf.5.en.html#relayhost_(default:_empty)>`__
   and `smtp_sasl_password_maps <https://manpages.debian.org/bookworm/postfix/postconf.5.en.html#smtp_sasl_password_maps_(default:_empty)>`__ configuration parameters.


.. _system-administration-mail-server-mail-size:

Set the maximum email size
--------------------------

Use the :term:`UCR variable` :envvar:`mail/messagesizelimit`
to set the maximum size in bytes for incoming and outgoing emails.
Restart Postfix after you change the setting,
as described in :ref:`system-administration-mail-server-restart`.
The default maximum size is ``10240000`` bytes.
If you set the value to ``0``, you effectively remove the limit.
Base64 encoding increases the size of email attachments by approximately one third.

.. _system-administration-mail-server-archive-folder:

Send copies of emails to an archive address
-------------------------------------------

If you set the :term:`UCR variable` :envvar:`mail/archivefolder` to an email address,
Postfix sends a blind carbon copy of all incoming and outgoing emails to that address.
The address must already exist.
It can be the email address of a user registered in Nubus for UCS
or an address associated with an account at an external email service.
By default, the variable has no value.

Then restart Postfix, as described in :ref:`system-administration-mail-server-restart`.

.. _system-administration-mail-server-soft-bounce:

Enable soft bounces
-------------------

Delivery errors, such as a non-existent recipient, can result in a mail bounce.
In that case, the mail server returns the undeliverable email to the sender.

If you set the :term:`UCR variable` :envvar:`mail/postfix/softbounce` to ``yes``,
Postfix deactivates locally generated bounces.
It also changes permanent SMTP rejection responses into temporary responses.
This setting helps keep email in the queue during mail server configuration.
The Postfix ``maximal_queue_lifetime`` setting determines
when Postfix considers an email undeliverable after temporary delivery errors.

.. _system-administration-mail-server-smtp-ports:

SMTP ports and email submission
-------------------------------

By default, Postfix on a Nubus for UCS mail server listens for connections
on three ports:

Port 25 - SMTP
   Reserve port 25 (``SMTP``) for other mail servers.
   By default, Postfix doesn't enable authentication on port 25.
   To allow users to submit email on port 25,
   you can enable authentication by setting the :term:`UCR variable`
   :envvar:`mail/postfix/mastercf/options/smtp/smtpd_sasl_auth_enable` to
   ``yes``.

Port 465 - SMTPS
   Port 465 (``SMTPS``) allows authentication and email submission
   through a connection that uses implicit TLS.

Port 587 - Submission
   Port 587 (``Submission``) allows authentication and email submission
   through a TLS-encrypted connection.
   The server requires ``STARTTLS``.

.. tip::

   For email submission from clients, use port 465 or port 587.

.. _system-administration-mail-server-post-screen:

Check incoming SMTP connections with postscreen
-----------------------------------------------

A mail server that's directly accessible from the internet
can receive unwanted email from spam senders, spambots, or malfunctioning mail servers.

To reduce the load on the mail server,
Postfix provides the :program:`postscreen` service.
It accepts incoming SMTP connections and performs lightweight tests.
Depending on the test results and configuration,
:program:`postscreen` passes connections to Postfix or terminates them.

By default, :program:`postscreen` isn't active.
To activate it, set the :term:`UCR variable`
:envvar:`mail/postfix/postscreen/enabled` to ``yes``.

You can configure :program:`postscreen` with UCR variables
that have the prefix :envvar:`mail/postfix/postscreen/`.
To list these variables and their descriptions,
run the command in :numref:`system-administration-mail-postscreen-variables-listing`.

.. code-block:: console
   :caption: List postscreen UCR variables
   :name: system-administration-mail-postscreen-variables-listing

   $ ucr search --verbose mail/postfix/postscreen/

.. note::

   After you change a UCR variable for :program:`postscreen`,
   reload the Postfix configuration with :command:`systemctl reload postfix`.

.. _system-administration-mail-server-maincf-local:

Add custom Postfix settings
---------------------------

You can modify the Postfix configuration in :file:`/etc/postfix/main.cf`
beyond the settings available through UCR variables.

If :file:`/etc/postfix/main.cf.local` exists,
UCR appends its content to :file:`main.cf`.
To transfer changes from :file:`main.cf.local` to :file:`main.cf`,
run the command in :numref:`system-administration-mail-postfix-commit-listing`.

.. code-block:: console
   :caption: Apply the local Postfix configuration
   :name: system-administration-mail-postfix-commit-listing

   $ ucr commit /etc/postfix/main.cf


To apply the changes, reload Postfix with the command in
:numref:`system-administration-mail-postfix-reload-listing`.

.. code-block:: console
   :caption: Reload Postfix
   :name: system-administration-mail-postfix-reload-listing

   $ systemctl reload postfix


If you set a Postfix variable in :file:`main.cf.local`
that already has a setting in :file:`main.cf`,
Postfix writes a warning to the :file:`/var/log/mail.log` file.

.. note::

   If Postfix doesn't behave as expected,
   first deactivate the settings in :file:`main.cf.local`.
   Rename the file or comment out its content.
   Then run :command:`ucr commit /etc/postfix/main.cf`
   and :command:`systemctl reload postfix`.
   This removes the local settings from the active Postfix configuration.
   Other UCR settings continue to affect the configuration.

.. _system-administration-mail-server-alias-expansion-limit:

Configure the alias expansion limit
-----------------------------------

When you send email to a group that contains nested groups,
Postfix may fail to deliver it if the virtual alias expansion exceeds its limit.
By default, Postfix limits the number of addresses
that virtual alias expansion produces to ``1000`` per original recipient.

For example, to increase the limit to ``5000`` addresses, follow these steps:

#. Add or edit the line in :numref:`system-administration-mail-alias-limit-listing`
   in :file:`/etc/postfix/main.cf.local`.

#. Apply the change as described in :ref:`system-administration-mail-server-maincf-local`.

#. Restart Postfix as described in :ref:`system-administration-mail-server-restart`.

.. code-block::
   :caption: Set the virtual alias expansion limit
   :name: system-administration-mail-alias-limit-listing

   virtual_alias_expansion_limit = 5000

.. _system-administration-mail-server-renamed-users:

Mailboxes after email address changes and user account deletion
---------------------------------------------------------------

The primary email address determines a user's mailbox, not the username.
The :term:`UCR variable` :envvar:`mail/dovecot/mailbox/rename` controls
what happens to the mailbox when the primary email address changes:

* If you set the variable to ``yes``, the system renames the user's IMAP mailbox.

* If you set the variable to ``no``, the user can't read previous emails
  through the new address.

  If the system retains the old mailbox and you assign its address to another user,
  that user gains access to the old mailbox.
  Whether the system retains the mailbox depends on
  :envvar:`mail/dovecot/mailbox/delete`.

The UCR variable :envvar:`mail/dovecot/mailbox/delete` controls
whether the system deletes the corresponding IMAP mailbox.
If you set the variable to ``yes``, the system deletes the mailbox
when you perform one of the following actions:

* Delete the user account.

* Remove the primary email address from the user account.

* Change the user's mail home server to another system.

By default, the value is ``no``,
and the system retains the mailbox when you perform one of these actions.

:numref:`system-administration-mail-server-renamed-users-table`
shows the effects of both variables ``mail/dovecot/mail/*``
when you change an email address.

.. _system-administration-mail-server-renamed-users-table:

.. list-table:: Renaming of email addresses
   :header-rows: 1
   :widths: 1 1 10

   * - ``…rename``
     - ``…delete``
     - Meaning

   * - ``yes``
     - ``no``
     - The system renames the existing mailbox and preserves its emails.
       The user can access them at the new address.

   * - ``yes``
     - ``yes``
     - The system renames the existing mailbox and preserves its emails.
       The user can access them at the new address.

   * - ``no``
     - ``no``
     - The system creates a new, empty mailbox and retains the old mailbox
       on disk under its old name.
       The user can't access the old mailbox through the new address.
       If you assign the old address to another user,
       that user can access the retained mailbox.

   * - ``no``
     - ``yes``
     - The system creates a new, empty mailbox and deletes the old mailbox
       from disk.

.. _system-administration-mail-server-homeserver:

Mail home servers and user distribution
---------------------------------------

The Nubus for UCS mail system can distribute users across multiple mail servers.
Each user has a mail home server that stores their mail data.
For email delivery, the system determines the responsible mail home server
from the LDAP directory.

Global IMAP folders also have an assigned mail home server.
For more information,
:external+uv-nubus-manual:ref:`nubus-domain-mail-shared-folders`
in :cite:t:`uv-nubus-manual`.

.. important::

   If you change a user's mail home server,
   the system doesn't automatically move the user's mail data to the new server.
   Depending on :envvar:`mail/dovecot/mailbox/delete`,
   the system can delete the mailbox on the original server.
   For details, see :ref:`system-administration-mail-server-renamed-users`.

.. _system-administration-mail-server-nfs:

Configure Dovecot for mail storage on NFS
-----------------------------------------

Dovecot supports storing emails and index files on cluster file systems and on NFS.
Some settings are necessary to prevent data loss in certain situations.

Each user has a configured mail home server.
The following settings assume that multiple servers don't access a mailbox
at the same time.

Set the following UCR variables to the specified values.
For information about setting UCR variables, see :ref:`system-administration-ucr-command-line-set`.

* :envvar:`mail/dovecot/process/mmap_disable` with value ``yes``

* :envvar:`mail/dovecot/process/dotlock_use_excl` with value ``yes``

* :envvar:`mail/dovecot/process/mail_fsync` with value ``always``

To improve performance, you can keep index files on the local server's disk
instead of storing them with the messages on NFS.
The index files are then available at :file:`/var/lib/dovecot/index/`.
To activate this option, set the :term:`UCR variable`
:envvar:`mail/dovecot/location/separate_index` to ``yes``.

NFS client and server configurations differ.
If you encounter problems, the following notes may help:

* If you use NFSv2, set
  :envvar:`mail/dovecot/process/dotlock_use_excl` to ``no``.
  A Nubus for UCS NFS server doesn't use NFSv2.

* If you don't use *lockd*, or if locking errors occur despite using *lockd*,
  set :envvar:`mail/dovecot/process/lock_method` to ``dotlock``.
  Nubus for UCS systems use *lockd*.
  This setting reduces performance but solves most locking-related errors.

* If you set :envvar:`mail/dovecot/process/mail_nfs_storage` to ``yes``,
  Dovecot flushes NFS caches when needed.
  If you set :envvar:`mail/dovecot/process/mail_nfs_index` to ``yes``,
  Dovecot flushes NFS caches after writing index files.
  These cache flushes don't always prevent errors.

.. seealso::

   For more information, see the following resources in the Dovecot documentation:

   `Mail Location Settings <https://doc.dovecot.org/2.3/configuration_manual/mail_location/>`__
      about mailbox locations.

   `Shared mailboxes <https://doc.dovecot.org/2.3/configuration_manual/shared_mailboxes/>`__
      about mailbox sharing.

   `NFS <https://doc.dovecot.org/2.3/configuration_manual/nfs/>`__
      about using Dovecot with NFS.

.. _system-administration-mail-server-limits:

Connection limits
-----------------

In the default Nubus for UCS configuration, Dovecot allows
``400`` concurrent connections for IMAP and ``400`` for POP3.

The number of IMAP connections per user depends on the clients they use:

* :spelling:word:`Webmail` opens a few short-lived connections.

* Desktop clients keep multiple connections open over a long period of time.

* Mobile clients keep a few connections open over a long period of time.
  They can leave connections open and consume resources.

The limits help protect against denial-of-service attacks
that open many connections and create many processes.

.. _system-administration-mail-server-limits-inspect-connections:

Inspect open connections
~~~~~~~~~~~~~~~~~~~~~~~~

To list the open connections,
run the command in :numref:`system-administration-mail-list-connections-listing`.

.. code-block:: console
   :caption: List open connections
   :name: system-administration-mail-list-connections-listing

   $ doveadm who

To display the total number of open connections,
run the command in :numref:`system-administration-mail-count-connections-listing`.

.. code-block:: console
   :caption: Count open connections
   :name: system-administration-mail-count-connections-listing

   $ doveadm who -1 | wc -l

.. _system-administration-mail-server-limits-adjust:

Adjust connection and process limits
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

You can modify the limits with the UCR variables ``mail/dovecot/limits/*``.
Some services use a default limit unless you configure a limit for the service.
Other services, such as ``auth`` and ``anvil``, have separate limits.
When you change a default limit, check whether you also need to adjust
the limits for individual services.

For the meaning of each variable,
see the `Service configuration <https://doc.dovecot.org/2.3/configuration_manual/service_configuration/>`__
in the Dovecot documentation.

Dovecot uses separate processes for login and email access.
You can configure the limits for these processes separately.
You can also configure the maximum number of concurrent connections to a service
separately from the maximum number of processes for that service.
For example, setting :envvar:`mail/dovecot/limits/default_client_limit` to ``3000``
changes the connection limit for the IMAP and POP3 services
but doesn't change the process limit.
With the default Nubus for UCS settings, Dovecot runs in *"High-security mode"*:
each connection uses a separate process.
The default process limit is ``400``, so it also limits connections to 400.

To allow 3000 clients to connect to their email,
increase both the connection limit and the process limit
as shown in :numref:`system-administration-mail-default-limits-listing`.

.. code-block:: console
   :caption: Increase the default connection and process limits
   :name: system-administration-mail-default-limits-listing

   $ ucr set mail/dovecot/limits/default_client_limit=3000
   $ ucr set mail/dovecot/limits/default_process_limit=3000
   $ doveadm reload

.. _system-administration-mail-server-limits-warnings:

Resolve limit warnings and verify connections
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Inspect :file:`/var/log/dovecot.info` for warnings.
For example, the log can contain the warnings in :numref:`system-administration-mail-limit-warnings-listing`.

.. code-block:: text
   :caption: Example connection-limit warnings
   :name: system-administration-mail-limit-warnings-listing

   config: Warning: service auth { client_limit=2000 } is lower than required under max. load (15000)
   config: Warning: service anvil { client_limit=1603 } is lower than required under max. load (12003)

The ``auth`` service handles login and SSL connections.
The ``anvil`` service collects statistics.
In this example, both services use their default limits.
Although the configuration permits 3000 POP3 and IMAP connections and processes,
the connection limits for ``auth`` and ``anvil`` are too low.
Insufficient connection limits can cause login failures.

The required values in the warnings are high because
``default_client_limit`` and ``default_process_limit`` increase limits
not only for IMAP and POP3, but also for services such as
``lmtp`` and ``managesieve-login``.
These services can start more processes that require monitoring
and can make more authentication requests.
This increases the possible number of concurrent connections
to the ``auth`` and ``anvil`` services.

Adjust the service client limits using the values from your log file.
For the example warnings, run the commands in :numref:`system-administration-mail-service-limits-listing`.

.. code-block:: console
   :caption: Adjust service client limits
   :name: system-administration-mail-service-limits-listing

   $ ucr set mail/dovecot/limits/auth/client_limit=15000
   $ ucr set mail/dovecot/limits/anvil/client_limit=12003
   $ doveadm reload

For example, :file:`/var/log/dovecot.info` can contain the warning
in :numref:`system-administration-mail-fd-warning-listing`.

.. code-block:: text
   :caption: Example file-descriptor limit warning
   :name: system-administration-mail-fd-warning-listing

   master: Warning: fd limit (ulimit -n) is lower than required under max. load (2000 < 15000),…
    because of service auth { client_limit }

The warning indicates that Dovecot needs a higher file-descriptor limit
under maximum load.

To check the effective file-descriptor limit,
follow these steps:

#. Identify the main process of the Dovecot service.
   Run the command in :numref:`system-administration-mail-dovecot-main-pid-listing`.
   If the command reports ``MainPID=0``,
   the service has no main process that you can inspect.
   In that case, don't continue with the following steps.

   .. code-block:: console
      :caption: Find the Dovecot service main process
      :name: system-administration-mail-dovecot-main-pid-listing

      $ systemctl show --property=MainPID dovecot.service

#. Verify that the reported process is the Dovecot master process
   with the command in :numref:`system-administration-mail-dovecot-process-listing`.
   Replace ``MAIN_PID`` with the process ID reported by the first command.

   .. important::

      If the reported process isn't the Dovecot master process,
      don't continue with the following step.

   .. code-block:: console
      :caption: Identify the Dovecot service main process
      :name: system-administration-mail-dovecot-process-listing

      $ ps -p MAIN_PID -o args=

#. If the process is the Dovecot master process,
   inspect its limits with the command in
   :numref:`system-administration-mail-dovecot-process-limits-listing`.
   Replace ``MAIN_PID`` with the Dovecot master process ID.
   In the output, check the soft and hard values in the ``Max open files`` row.
   Compare the soft limit with the value required by the warning.

   .. code-block:: console
      :caption: Inspect the Dovecot process limits
      :name: system-administration-mail-dovecot-process-limits-listing

      $ cat /proc/MAIN_PID/limits

After changing the limit, restart Dovecot with the command in
:numref:`system-administration-mail-dovecot-restart-listing`.
After the restart, repeat the commands in
:numref:`system-administration-mail-dovecot-main-pid-listing`,
:numref:`system-administration-mail-dovecot-process-listing`, and
:numref:`system-administration-mail-dovecot-process-limits-listing`
using the new process ID.

.. code-block:: console
   :caption: Restart Dovecot
   :name: system-administration-mail-dovecot-restart-listing

   $ systemctl restart dovecot

Inspect the log file for new connection-limit and file-descriptor warnings
after the restart.
Verify that the IMAP and POP3 services accept the required number of connections.
In this example, the target is 3000 connections for each service.

By default, Nubus for UCS configures Dovecot to run in *"High-security mode"*.
For installations with tens of thousands of users,
Dovecot offers *"High-performance mode"*.
For details about its configuration, see :cite:t:`ucs-performance-guide`.
