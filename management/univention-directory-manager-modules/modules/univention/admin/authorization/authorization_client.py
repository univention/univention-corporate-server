#!/usr/bin/python3
# SPDX-FileCopyrightText: 2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only
"""Cerbos authorization client."""

from __future__ import annotations

import socket
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import httpx
from cerbos.sdk.client import CerbosClient
from cerbos.sdk.model import Principal, Resource, ResourceList
from httpcore.backends import sync as httpcore_sync


if TYPE_CHECKING:
    from collections.abc import Iterable

__all__ = ('CerbosAuthorizationClient', 'CerbosError', 'Principal', 'Resource')

_create_connection = socket.create_connection


def _create_connection_nodelay(*args, **kwargs):
    # httpx 0.23 writes headers and body separately; with Nagle the body waits ~40 ms for Cerbos's delayed ACK.
    sock = _create_connection(*args, **kwargs)
    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    return sock


httpcore_sync.socket.create_connection = _create_connection_nodelay


@dataclass(frozen=True)
class CerbosCheckResult:
    """Allowed actions for one checked UDM target."""

    target_id: str
    actions: frozenset[str]


class CerbosError(Exception):
    pass


class CerbosAuthorizationClient:
    """Thin adapter around the Cerbos Python SDK."""

    def __init__(self, endpoint: str = 'http://localhost:3592', *, tls_verify: bool = True):
        self.endpoint = endpoint
        self.tls_verify = tls_verify
        self._client = None

    @property
    def client(self):
        if self._client is None:
            self._client = CerbosClient(self.endpoint, tls_verify=self.tls_verify, timeout_secs=61.0)
        return self._client

    def check_actions(self, principal: Principal, resource: Resource, actions: Iterable[str]) -> list[CerbosCheckResult]:
        """Check ``actions`` for ``principal`` on each UDM resource."""
        actions = sorted(set(actions))
        # Cerbos rejects a principal without roles; without a role policy nothing is allowed anyway.
        if not actions or not principal.roles:
            return CerbosCheckResult(resource.id, frozenset())

        batch_resources = ResourceList()
        batch_resources.add(resource, actions)

        try:
            response = self.client.check_resources(principal=principal, resources=batch_resources)
        except httpx.ConnectError:
            raise CerbosError('Connection refused')
        except httpx.ReadTimeout:
            raise CerbosError('Read timeout')
        return CerbosCheckResult(resource.id, frozenset(self._allowed_actions(response, resource, actions)))

    def check_actions_bulk(self, principal: Principal, resources: Iterable[Resource], actions: Iterable[str]) -> list[CerbosCheckResult]:
        """Check ``actions`` for ``principal`` on each UDM resource."""
        actions = sorted(set(actions))
        resources = list(resources)
        if not resources or not actions or not principal.roles:
            return [CerbosCheckResult(resource.id, frozenset()) for resource in resources]

        batch_resources = ResourceList()
        for resource in resources:
            batch_resources.add(resource, actions)

        try:
            response = self.client.check_resources(principal=principal, resources=batch_resources)
        except httpx.ConnectError:
            raise CerbosError('Connection refused')
        except httpx.ReadTimeout:
            raise CerbosError('Read timeout')
        return [
            CerbosCheckResult(resource.id, frozenset(self._allowed_actions(response, resource, actions)))
            for resource in resources
        ]

    def _allowed_actions(self, response: Any, resource: Resource, actions: list[str]) -> set[str]:
        response.raise_if_failed()  # TODO: handle
        resource_res = response.get_resource(resource.id)
        allowed: set[str] = set()
        for action in actions:
            if resource_res.is_allowed(action):
                allowed.add(action)
        return allowed
