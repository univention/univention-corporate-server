# SPDX-FileCopyrightText: 2026-2027 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

from setuptools import setup
from setuptools.command.build_py import build_py


class ServerBuild(build_py):
    def find_package_modules(self, package, package_dir):
        return [
            module for module in super().find_package_modules(package, package_dir)
            if module[:2] != ('univention.admin.rest', 'async_client')
        ]


setup(cmdclass={'build_py': ServerBuild})
