#!/bin/bash

# SPDX-FileCopyrightText: 2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

# Univention Samba4
#  Systemd reload script
#
# This script exists for the sole purpose of reloading systemd units after UCR
# variables were changed that modify unit files.

systemctl daemon-reload
