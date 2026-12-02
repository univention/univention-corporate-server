.. SPDX-FileCopyrightText: 2021 - 2026 Univention GmbH
.. SPDX-License-Identifier: AGPL-3.0-only

.. _system-administration-mail-ox-connector:

OX Connector
============

:program:`OX Connector` is an app in the Univention App Center.
It synchronizes selected users and groups to :program:`OX App Suite` installations,
including remote installations such as a hosted OX App Suite.
Starting with :program:`OX Connector` version ``2.1.2``
and :program:`OX App Suite` version ``7.10.6-ucs4``,
the connector also integrates with :program:`OX App Suite`
from the Univention App Center to provision user and group accounts.

.. warning::

   Versions of the :program:`OX App Suite` app from the App Center
   before ``7.10.6-ucs4`` include their own synchronization.
   :program:`OX Connector` doesn't synchronize with those versions.
   Don't use the connector with these versions of the app.

.. seealso::

   OX Connector documentation
      For more information about the integration with the :program:`OX App Suite` app
      from the Univention App Center, refer to
      :external+uv-ox-connector:ref:`ox-connector-limitations-integration-app-suite`
      in :cite:t:`ox-connector-doc`.
