.. SPDX-FileCopyrightText: 2025-2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _da-intro:

************
Introduction
************

.. warning::

   Delegative administration is an experimental feature.
   Don't use it in production yet.
   There are still many shortcomings
   and in particular things like configuration can and will change in upcoming releases.

This document describes the concepts, setup, and configuration
of delegative administration for Univention Nubus
and wants to enable experienced Nubus administrators
to test this experimental feature.

With delegative administration Univention Nubus provides a mechanism
that enables organizations to implement a decentralized model of managing the LDAP directory
through the *Management UI* and the *UDM HTTP REST API*.
It's possible to assign roles to user objects.
The roles define what a user can do to the LDAP directory through their user object,
which objects the user can read, modify, create, or delete.

A common use case is a manager or administrator for an organizational unit within the directory service.
Users with such an assigned role can manage other user objects and group objects of a specific position in the directory service,
for example ``ou=bremen,dc=example,dc=org``.
However, depending on the exact configuration,
users with such a role can't manage or even see objects from other positions.

.. _da-intro-engines:

Authorization engines
=====================

UDM can evaluate the permissions of delegative administration
with one of the following authorization engines:

Guardian
   A central policy decision point based on Cerbos.
   UCS 5.2-8 provides Guardian as an experimental feature.
   Other services can use Guardian with the same roles.
   For information about installing, configuring,
   and operating Guardian,
   see :external+uv-ucs-operation:ref:`iam-authorization-engine`
   in :cite:t:`uv-ucs-operation`.

Local guardian (deprecated)
   A component inside UDM.
   UDM uses the local guardian by default.
   The local guardian is deprecated.
   UCS 5.3-0 no longer supports it.

Both engines use the same roles
and the same format for role definitions.
Where the setup, configuration, or behavior differs,
this document describes both engines.
To switch from the local guardian to Guardian,
see :ref:`da-migration-guardian`.

..
  TODO: After the section introduction, we need some more short sections:

  Although it's in the lines in the second paragraph, we should have an
  explicit section about the audience and the required knowledge and skills.

.. _da-feedback:

Feedback
========

The Univention development team is happy to receive feedback
to improve the experimental version of the delegative administration feature
and to make it a helpful and supported addition to the Nubus product.
For general feedback, use the `feedback form <https://www.univention.com/feedback/?ext-delegative-administration=generic>`_.
For feedback on explicit sections,
use the section feedback
that appears to the right of the section heading when you mouse over it.

.. _da-technical-requirements:

Technical requirements
======================

The current implementation has the following technical requirements:

* Delegative administration only supports the UCS system roles |UCSPRIMARYDN| and |UCSBACKUPDN|.

* With Guardian,
  you need UCS 5.2-8 or later with the latest errata updates.
  The package :program:`univention-guardian-server` must be installed
  on the |UCSPRIMARYDN| and on every |UCSBACKUPDN|.

* With the deprecated local guardian,
  you need UCS 5.2-2 or later with the latest errata updates.
  UCS 5.3-0 and later versions don't support the local guardian.

.. _da-limits:

Limits and known issues
=======================

.. important::

   Nubus supports delegative administration for the *Management UI* (*UMC*) and *UDM HTTP REST API* services.
   However, it isn't available for the UDM command-line interface.


Delegative administration is in an early development stage
and many things are still missing or not fully implemented,
with several missing or incomplete features.
Beware the following limitations:

* This is a minimal viable product intended for testing purposes only,
  without a stable update path for setup or configuration.
  Don't use it in production, yet.

* Use it only in UCS environments with up to 2,000 directory objects.

* The configuration and customization may break any time.

* Future releases will add more restrictions for searches,
  for example for the properties that users can use in search filters.

* The format of role definitions and role assignments may change,
  including the format of role contexts,
  such as ``udm:contexts:position``.

* For some searches,
  UDM doesn't pass the objects to the authorization engine
  in the representation of the *UDM HTTP REST API*,
  but in the internal representation of UDM.
  Therefore, role definitions with conditions on property values
  don't work reliably for all searches.

* Delegative administration only supports authorization between the *UMC*,
  the *UDM HTTP REST API*, and the LDAP directory.
  Specifically, it has no effect on which modules
  users can see or use in the *UMC* or *UDM HTTP REST API*,
  such as the user or group management modules.
  Rather, it only affects what users can do with these modules.
  You must configure which modules users can see and use separately.

  For information about *UMC*,
  see :external+uv-ucs-operation:ref:`management-interface-delegated-administration`
  in :cite:t:`uv-ucs-operation`.

  For information about the *UDM HTTP REST API*,
  see :external+uv-nubus-kubernetes-customization:ref:`customization-api-udm-rest`
  in :cite:t:`uv-nubus-kubernetes-customization`.

.. _da-features:

Features
========

Delegative administration offers the following features:

* Role-based authorization in UDM validates on the basis of the role definition
  if the actor has the permission to do what they want to do
  when the actor accesses the LDAP directory
  through the UMC user and group management modules.

* Administrators can define roles
  and assign them to user and group objects.
  Group members inherit the roles assigned to their group.
  Therefore, you can implement authorization based on group membership.

* Every role defines a list of permissions.
  Permissions define what a role can do in the directory.

* The UDM library checks the authorization for the roles of the signed-in user
  before accessing the directory database
  or returning directory objects from the database.

.. _da-roles:

Roles for delegative administration
===================================

UCS provides the following default roles for delegative administration:

.. _da-roles-domain-administrator:

``udm:default-roles:domain-administrator``
  Can perform CRUD operations for every object on every position in the directory.
  With Guardian,
  the permissions of this role are built in
  and you can't change them in role definition files.

.. _da-roles-organization-unit-admin:

``udm:default-roles:organizational-unit-admin``
  Can perform CRUD operations on user and group objects
  on a particular position in the directory.

.. _da-roles-linux-ou-client-manager:

``udm:default-roles:linux-ou-client-manager``
  Can perform CRUD operations on objects of type ``computers/linux``
  on a particular position in the directory.

.. _da-roles-helpdesk-operator:

``udm:default-roles:helpdesk-operator``
  Can reset the password for user objects
  in a particular position in the directory.

.. _da-roles-domain-user:

``udm:default-roles:domain-user``
  Can read their own object.

.. _da-roles-self-service-profile:

``udm:default-roles:self-service-profile``
  Can modify their own profile information.
