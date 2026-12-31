# SPDX-FileCopyrightText: 2026-2027 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

import os
from pathlib import Path


__all__ = ('ROOT_PATH', 'TEMPLATES_DIR', 'WWW_DIR')
_DATA_DIR = Path(__file__).resolve().parent


def get_data_path(subdirectory: str, system_path: str) -> str:
    """Locate Debian-installed resources or fall back to wheel package data."""
    if Path(system_path).is_dir():
        return system_path
    return str(_DATA_DIR / subdirectory)


_root_path = os.environ.get('UDM_REST_API_ROOT_PATH', '').strip().strip('/')
ROOT_PATH = f'/{_root_path}' if _root_path else ''
TEMPLATES_DIR = get_data_path('templates', '/usr/share/univention-directory-manager-rest/templates/')
WWW_DIR = get_data_path('www', '/var/www/univention/udm')
