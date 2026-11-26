#!/usr/bin/python3
#
# SPDX-FileCopyrightText: 2004-2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

import os

from setuptools import Extension, setup


# Type checkers install the package on hosts without libunivention-license.
ext_modules = [] if os.environ.get('UNIVENTION_SKIP_EXTENSIONS') else [
    Extension('univention.license', ['python/univention/py_license.c'], libraries=['univentionlicense']),
]

setup(
    ext_modules=ext_modules,
)
