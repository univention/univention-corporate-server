.. SPDX-FileCopyrightText: 2021-2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _end-user-self-service:

*********************
End User Self Service
*********************

For general information about the *End User Self Service*,
see :external+uv-nubus-manual:ref:`nubus-user-management-self-service`
in :cite:t:`uv-nubus-manual`.
This section describes the *End User Self Service* configuration
specific to Nubus for UCS.

On this page, you find the following sections:

* :ref:`end-user-self-service-installation`
* :ref:`end-user-self-service-contact-information`
* :ref:`end-user-self-service-registration`
* :ref:`end-user-self-service-deregistration`

.. _end-user-self-service-installation:

Installation and activation
===========================

To enable users to manage their passwords on their own
through the *End User Self Service*,
you need to install the following UCS components through the *App Center*
to your UCS domain:

* :program:`Self Service Backend`
* :program:`Self Service`

:Endpoint: :samp:`https://{{fqdn-to-ucs-appliance}}/univention/selfservice/`

You can use the following Univention Configuration Registry (UCR) variables
to activate or deactivate individual features of the *End User Self Service* password management.
They also activate or deactivate the corresponding entries in the portal.
Additionally, you can adjust the portal entries manually,
because they're just normal portal entries.

.. envvar:: self-service/backend-server

   Defines the UCS system
   that has the :program:`Self Service Backend` app installed.

   :Default value: Installation initializes it to the value in :envvar:`ldap/master`.
   :Type: string

.. envvar:: umc/self-service/passwordreset/backend/enabled

   Activates the *Password forgotten* functionality in the *End User Self Service*.

   You need to provide this setting on the Nubus for UCS node
   that you defined as :program:`Self Service Backend`
   through the UCR variable
   :envvar:`self-service/backend-server`,
   because the *End User Self Service* forwards requests for password reset
   to the configured backend.

   :Default value: ``true``
   :Type: boolean

.. envvar:: umc/self-service/protect-account/backend/enabled

   Activates the *Protect account* functionality in the *End User Self Service*.

   You need to provide this setting on the Nubus for UCS node
   that you defined as :program:`Self Service Backend`
   through the UCR variable
   :envvar:`self-service/backend-server`,
   because the *End User Self Service* forwards requests for account protection
   to the configured backend.

   :Default value: ``true``
   :Type: boolean

.. envvar:: umc/self-service/service-specific-passwords/backend/enabled

   Activates the service-specific passwords in the *End User Self Service*.

   You need to provide this setting on the Nubus for UCS node
   that you defined as :program:`Self Service Backend`
   through the UCR variable
   :envvar:`self-service/backend-server`,
   because the *End User Self Service* forwards requests for service-specific passwords
   to the configured backend.

   Nubus supports only the RADIUS service.
   For more information,
   see :external+uv-ucs-manual:ref:`ip-config-radius-configuration-service-specific-password`.

   :Default value: ``false``
   :Type: boolean

.. seealso::

   :external+uv-nubus-manual:ref:`nubus-portal-management`
      in :cite:t:`uv-nubus-manual`
      for information about how to edit portal entries.

.. _end-user-self-service-contact-information:

Contact information
===================

Users can view and update their own contact information through the *End User Self Service*.
Administrators control which attributes users can modify and which ones are read-only.

To configure the contact information in the *End User Self Service*,
use the following UCR variables:

.. envvar:: self-service/ldap_attributes

   This variable configures the *LDAP* attributes
   that users can modify on their own user account.
   You need to set the variable on the system
   defined in :envvar:`self-service/backend-server`.
   It must be the :term:`UCS Primary Directory Node`
   or a :term:`UCS Backup Directory Node`.
   On that system,
   the UCR module generates and activates the ACL definition list
   in the directory service.
   If you empty the variable on that system,
   the UCR module removes the ACL definition list.

   :Default value: ``jpegPhoto,mail,telephoneNumber,roomNumber,departmentNumber,st,c,homePhone,mobile,homePostalAddress``
   :Type: List of strings, separated by commas

.. envvar:: self-service/udm_attributes

   Defines a comma-separated list of UDM attributes
   that the *Self Service* shows on the *Contact information* page
   where users can modify their user account.

   You need to set this UCR variable on all Nubus for UCS systems
   where you have installed the :program:`Self Service` app,
   and on the :term:`UCS Primary Directory Node`.

   :Default value: ``jpegPhoto,e-mail,phone,roomnumber,departmentNumber,country,homeTelephoneNumber,mobileTelephoneNumber,homePostalAddress``
   :Type: List of strings, separated by commas

.. envvar:: self-service/udm_attributes/read-only

   Defines the UDM attributes as a comma-separated list of strings
   that the *Self Service* marks as read-only on the *Contact information*.
   The UCR variable
   :envvar:`self-service/udm_attributes`
   must include the UDM attributes.

   You need to set this UCR variable on all Nubus for UCS systems
   where you have installed the :program:`Self Service` app
   and on the :term:`UCS Primary Directory Node`.

   To ensure this variable works as intended,
   remove the *LDAP* attributes specified in the UCR variable
   :envvar:`self-service/ldap_attributes`
   that you want to be read-only.
   Otherwise, these *LDAP* attributes keep the corresponding *UDM* attributes writable.

   :Default value: not defined
   :Type: List of strings, separated by commas

.. envvar:: umc/self-service/profiledata/enabled

   Set the value of this variable to ``true`` on all involved Nubus for UCS systems
   to enable the profile data mechanism.

   On the system defined in :envvar:`self-service/backend-server`,
   the variable also controls the ACL definition list
   for the attributes in :envvar:`self-service/ldap_attributes`.
   If you change the value from ``true`` to ``false`` on that system,
   the UCR module removes the ACL definition list from the directory service,
   and users can't modify these attributes on any system.
   Package updates and changes to :envvar:`self-service/backend-server`
   don't remove the ACL definition list.

   :Default value: ``true``
   :Type: boolean

.. envvar:: umc/self-service/allow-authenticated-use

   This variable defines whether the *End User Self Service* requires username and password
   when users open and modify their own user profile
   if they have already signed in to the *Portal*.

   The :program:`Self Service` automatically sets the value to ``true``
   during installation.
   ``true`` means that the *End User Self Service* uses an existing Portal session
   and doesn't ask for username and password if the user has already signed in.

   :Default value: ``true``
   :Type: boolean


.. important::

   The :envvar:`self-service/ldap_attributes` and :envvar:`self-service/udm_attributes`
   variables must match each other.
   You can fetch the attribute names and their mapping through the command in
   :numref:`nubus-user-management-self-service-contact-info-listing`.

   .. code-block:: console
      :caption: Fetch attribute names and mapping
      :name: nubus-user-management-self-service-contact-info-listing

      $ python3 -c 'from univention.admin.handlers.users.user import mapping; \
        print("\n".join( \
        map("{0[0]:>30s} {0[1][0]:<30s}".format, sorted(mapping._map.items()))) \
        )'

.. seealso::

   :external+uv-nubus-manual:ref:`nubus-user-management-self-service-contact-info`
      in :cite:t:`uv-nubus-manual`
      for information about modifying user contact information.

.. _end-user-self-service-malware-scan:

Malware scan of uploaded files
==============================

The *End User Self Service* can scan uploaded files, such as profile pictures, for malware.
It sends each file to an *ICAP* service, for example :program:`c-icap` with :program:`ClamAV`.
The scan applies to the *Contact information* page and to the user registration.

If the *ICAP* service finds malware,
the *End User Self Service* rejects the file and doesn't save the changes.
If the *ICAP* service isn't available or can't scan the file,
the *End User Self Service* also rejects the file.

To configure the malware scan,
use the following UCR variables:

.. envvar:: umc/self-service/malware-scan/icap/url

   Defines the URL of the *ICAP* service that scans uploaded files,
   for example ``icap://antivir-icap:1344/avscan``.
   Use the scheme ``icaps://`` for a connection with TLS.
   If you don't set the variable,
   the *End User Self Service* doesn't scan uploaded files.

   You need to set this UCR variable on the :term:`UCS Primary Directory Node`
   and on all Nubus for UCS systems where you have installed the :program:`Self Service` app.

   :Default value: not defined
   :Type: string

.. envvar:: umc/self-service/malware-scan/icap/timeout

   Defines the time in seconds that the *End User Self Service* waits for the *ICAP* service
   to scan all uploaded files of one request.

   :Default value: ``30``
   :Type: integer

.. envvar:: umc/self-service/malware-scan/icap/ca-file

   Defines the path to a PEM file with the CA certificates
   that signed the certificate of the *ICAP* service.
   The *End User Self Service* uses the file for connections with TLS,
   with the scheme ``icaps://``.
   If you don't set the variable,
   the *End User Self Service* uses the CA certificates of the system.
   The *End User Self Service* always verifies the certificate of the *ICAP* service.

   :Default value: not defined
   :Type: string

.. envvar:: umc/self-service/malware-scan/max-files

   Defines the maximum number of files that a user can upload in one request
   when the malware scan is active.
   All upload attributes of the request count together.
   The *End User Self Service* rejects a request with more files
   before it scans or saves any file.
   The value ``0`` allows no files.

   :Default value: ``10``
   :Type: integer

To apply the changes,
you need to restart the *UMC Server*
as described in :ref:`restart-umc-server`.

.. note::

   In containers, you can also use the environment variables
   ``SELF_SERVICE_MALWARE_SCAN_ICAP_URL``, ``SELF_SERVICE_MALWARE_SCAN_ICAP_TIMEOUT``,
   ``SELF_SERVICE_MALWARE_SCAN_ICAP_CA_FILE`` and ``SELF_SERVICE_MALWARE_SCAN_MAX_FILES``.
   If you set them, they have priority over the UCR variables.

.. note::

   The URL must point to the malware scan service of the *ICAP* server.
   The *End User Self Service* can't detect if the service doesn't scan the files.
   Some *ICAP* services only scan specific file types.
   For :program:`c-icap`, make sure that the setting ``virus_scan.ScanFileTypes``
   includes the file types that users can upload,
   for example ``JPEG``, ``PNG`` and ``WEBP`` for profile pictures.

.. _end-user-self-service-registration:

User registration
=================

The *End User Self Service* allows users to register themselves.
The registration creates a user account
that the user must verify through email.

.. seealso::

   :external+uv-nubus-manual:ref:`nubus-user-management-user-registration`
      in :cite:t:`uv-nubus-manual`
      for information about using the self-registration.

.. _end-user-self-service-registration-registration-form:

Registration form
-----------------

You can configure properties of the *Create an account* page
and the account creation itself
with the following Univention Configuration Registry (UCR) variables.

.. important::

   You need to set these UCR variables
   on the Nubus for UCS system that provides :program:`Self Service Backend`
   as defined in the UCR variable :envvar:`self-service/backend-server`,
   because the self-service registration forwards requests to the Self Service backend.

.. envvar:: umc/self-service/account-registration/backend/enabled

   Activates the backend functionality for account creation.

   :Default value: ``false``
   :Type: boolean

.. envvar:: umc/self-service/account-registration/usertemplate

   Defines the DN of the user template
   that the *Self Service* uses to create an account
   through the *Create an account* page.

   If the variable has no value,
   the *Self Service* doesn't use a user template.

   For information about user account templates,
   see :external+uv-nubus-manual:ref:`nubus-user-templates`
   in :cite:t:`uv-nubus-manual`.

   :Default value: ``cn=selfserviceregistrationtemplate,cn=templates,cn=univention,$ldap_base``.
   :Type: string

.. envvar:: umc/self-service/account-registration/usercontainer

   Defines the DN of the container in the directory service
   where the *Self Service* stores the user account objects
   created through the *Create an account* page.

   If the variable has no value,
   the *Self Service* uses the default user containers from UDM
   for user account objects.

   :Default value: ``cn=self registered users,$ldap_base``
   :Type: string

.. envvar:: umc/self-service/account-registration/udm_attributes

   Defines a comma-separated list of UDM attributes
   that the *Self Service* shows on the *Create an account* page.

   :Default value: ``firstname,lastname,username``.
   :Type: List of strings, separated by commas

.. envvar:: umc/self-service/account-registration/udm_attributes/required

   Defines the UDM attributes as a comma-separated list of strings
   that the *Self Service* marks as required on the *Create an account* page.
   The UCR variable
   :envvar:`umc/self-service/account-registration/udm_attributes`
   must include the UDM attributes.

   :Default value: ``lastname,username``
   :Type: List of strings, separated by commas

.. _end-user-self-service-registration-email-verification:

Email verification
------------------

When users register through the *Self Service*,
they receive a verification email with a token
to confirm their email address.
This section describes
how to configure the verification email and token properties.

You can configure properties of the *verification email*
and of the verification token
through the following Univention Configuration Registry variables.
For information about the verification process,
see :external+uv-nubus-manual:ref:`nubus-user-management-user-registration-email-verification`
in :cite:t:`uv-nubus-manual`.

.. important::

   You need to set these UCR variables
   on the Nubus for UCS system that provides :program:`Self Service Backend`
   as defined in the UCR variable :envvar:`self-service/backend-server`,
   because the self-service registration forwards requests to the Self Service backend.

.. envvar:: umc/self-service/account-verification/email/webserver_address

   Defines the ``host`` part to use in the verification URL.
   The default value uses
   the fully qualified domain name of the :program:`Self Service Backend`
   as defined through the UCR variable
   :envvar:`self-service/backend-server`.

   :Default value: fully qualified domain name of the :program:`Self Service Backend`
   :Type: string

.. envvar:: umc/self-service/account-verification/email/sender_address

   Defines the sender address of the verification email.

   :Default value: :samp:`Account Verification Service <noreply@{FQDN}>`
   :Type: string

.. envvar:: umc/self-service/account-verification/email/server

   Defines the server name or IP address of the mail server to use.

   :Default value: ``localhost``
   :Type: string

.. envvar:: umc/self-service/account-verification/email/text_file

   Defines the path to a text file
   that the *Self Service* uses for the text body of the verification email.
   The text can contain the following strings.
   The *Self Service* substitutes them accordingly.

   ``{link}``
      URL to the *Self Service* page.

   ``{token}``
      The token string that the user can enter on the *Self Service* page
      to verify their email address.

   ``{tokenlink}``
      URL to the *Self Service* page
      that already includes the ``{token}``.

   ``{username}``
      The username of the user's account.

   :Default value: :file:`/usr/share/univention-self-service/email_bodies/verification_email_body.txt`
   :Type: string

.. envvar:: umc/self-service/account-verification/email/token_length

   Defines the number of characters
   that the *Self Service* uses for the verification token.

   :Default value: ``64``
   :Type: unsigned integer

.. _end-user-self-service-registration-account-activation:

Account activation
------------------

When the user clicks the verification link from the email,
the web browser shows the *Account verification* page of the *Self Service*.
For information about how to verify the registered user account,
see :external+uv-nubus-manual:ref:`nubus-user-management-user-registration-account-activation`
in :cite:t:`uv-nubus-manual`.

This section provides information about how to configure the account verification.

.. important::

   You need to set these UCR variables
   on the Nubus for UCS system that provides :program:`Self Service Backend`
   as defined in the UCR variable :envvar:`self-service/backend-server`,
   because the self-service registration forwards requests to the Self Service backend.

.. envvar:: umc/self-service/account-verification/backend/enabled

   Activates the *Account verification* functionality in the *Self Service*.

   :Default value: ``false``
   :Type: boolean

Handle sign-in for user accounts with an unverified email address
   You can configure single sign-on
   to require self-registered users to first verify their email address.

   Use the UCR variable
   :external+uv-keycloak-app:envvar:`ucs/self/registration/check_email_verification`.

User notification for user accounts with an unverified email address
   You can configure the user notification on the single sign-on page
   for self-registered user accounts with an unverified email address.
   Use the following UCR variables:

   * :external+uv-keycloak-app:envvar:`keycloak/login/messages/en/accountNotVerifiedMsg`
   * :external+uv-keycloak-app:envvar:`keycloak/login/messages/de/accountNotVerifiedMsg`

Since UCS 5.2, the :program:`Keycloak` app is the default identity provider.
For information about Keycloak settings,
see :external+uv-keycloak-app:ref:`app-settings` in the :cite:t:`ucs-keycloak-doc`.

.. _end-user-self-service-deregistration:

User deregistration
===================

The :program:`Self Service` allows users
to request the deletion of their user account.

.. _end-user-self-service-deregistration-request:

Deregistration request
----------------------

If a user requests to delete their account,
Nubus doesn't delete the user account directly,
but deactivates it.
If the user has a ``PasswordRecoveryEmail`` defined,
Nubus sends a notification email.
In addition,
Nubus sets the following attributes of the user account:

* ``DeregisteredThroughSelfService`` to ``TRUE``
* ``DeregistrationTimestamp`` to the current time in the `GeneralizedTime LDAP syntax <ldap-generalized-time_>`_.

Use the following UCR variables to configure user self-deregistration.

.. envvar:: umc/self-service/account-deregistration/enabled

   Activates the *Delete my account* button on the *Your profile* page
   of the *Self Service*.

   :Default value: not defined
   :Type: boolean

.. envvar:: umc/self-service/account-deregistration/email/sender_address

   Defines the sender address of the notification email
   about a user account deletion request.

   :Default value: :samp:`Password Reset Service <noreply@{FQDN}>`
   :Type: string

.. envvar:: umc/self-service/account-deregistration/email/server

   Defines the server name as fully qualified domain name
   or IP address of the mail server
   for sending the notification email about a user account deletion request.

   :Default value: ``localhost``
   :Type: string

.. envvar:: umc/self-service/account-deregistration/email/text_file

   Defines the path to a text file
   that the *Self Service* uses for the text body of the notification email.
   The text can contain the following strings.
   The *Self Service* substitutes them accordingly.

   ``{username}``
      The username of the user's account.

   :Default value: :file:`/usr/share/univention-self-service/email_bodies/deregistration_notification_email_body.txt`
   :Type: string

.. _end-user-self-service-deregistration-cleanup:

Account cleanup
---------------

The *Self Service* provides a script at
:file:`/usr/share/univention-self-service/delete_deregistered_accounts.py`
that you can use
to delete all ``users/user`` objects
that have
the ``DeregisteredThroughSelfService`` attribute set to ``TRUE``
and whose ``DeregistrationTimestamp`` attribute is older than a specified time.

.. _end-user-self-service-deregistration-manual-deletion:

Manually delete de-registered user accounts
   The command in :numref:`end-user-self-service-deregistration-delete-listing`
   deletes user accounts whose ``DeregistrationTimestamp`` is older than 5 days and 2 hours.

   .. code-block:: console
      :caption: Example for deleting de-registered and deactivated user accounts
      :name: end-user-self-service-deregistration-delete-listing

      $ /usr/share/univention-self-service/delete_deregistered_accounts.py \
        --timedelta-days 5 \
        --timedelta-hours 2

.. _end-user-self-service-deregistration-script-arguments:

Script arguments
   For the possible arguments of the script,
   see :numref:`end-user-self-service-deregistration-script-arguments-listing`.

   .. code-block:: console
      :caption: Available arguments for :file:`delete_deregistered_accounts.py`
      :name: end-user-self-service-deregistration-script-arguments-listing

      $ /usr/share/univention-self-service/delete_deregistered_accounts.py --help

.. _end-user-self-service-deregistration-scheduled-deletion:

Scheduled deletion of de-registered user accounts
   You can schedule the script to run regularly.
   Create a cron job through a UCR variable,
   as shown in :numref:`end-user-self-service-deregistration-schedule-listing`.

   .. code-block:: console
      :caption: Schedule deletion of de-registered user accounts
      :name: end-user-self-service-deregistration-schedule-listing

      $ ucr set cron/delete_deregistered_accounts/command=\
      /usr/share/univention-self-service/delete_deregistered_accounts.py\
      ' --timedelta-days 30'\
        cron/delete_deregistered_accounts/time='00 06 * * *'  # daily at 06:00

For more information about how to set cron jobs through UCR variables,
see
:ref:`system-administration-cron-ucr`.

.. _ldap-generalized-time: https://ldapwiki.com/wiki/Wiki.jsp?page=GeneralizedTime
