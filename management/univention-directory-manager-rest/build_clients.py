# SPDX-FileCopyrightText: 2026-2027 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only
"""
Stage client distributions from shared sources; optionally build wheels/sdists.

Run ``python3 build_clients.py`` to build both clients into dist/.
Run ``python3 -m build`` in the source root to build the server.
Debian packaging uses ``--prepare-only`` before invoking pybuild.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-only', action='store_true')
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    source = root / 'src/univention/admin/rest'
    environment = os.environ.copy()

    if not args.prepare_only and not environment.get('SETUPTOOLS_SCM_PRETEND_VERSION'):
        version = subprocess.check_output(['dpkg-parsechangelog', '-SVersion'], cwd=root, text=True).strip()
        environment['SETUPTOOLS_SCM_PRETEND_VERSION'] = re.sub(r'-[^-]*$', '', re.sub(r'^\d+:', '', version))

    for component in ('client', 'async-client'):
        destination = root / 'build' / component
        if destination.exists():
            shutil.rmtree(destination)

        destination.mkdir(parents=True)
        shutil.copy2(root / f'python-{component}/pyproject.toml', destination)
        shutil.copy2(root / 'debian/copyright', destination / 'copyright')
        target = destination / 'src/univention/admin/rest'
        target.mkdir(parents=True)
        if component == 'client':
            shutil.copytree(source / 'client', target / 'client', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        else:
            shutil.copy2(source / 'async_client.py', target)

        if not args.prepare_only:
            subprocess.run(
                [sys.executable, '-m', 'build', '--no-isolation', '--outdir', str(root / 'dist'), str(destination)],
                env=environment, check=True,
            )


if __name__ == '__main__':
    main()
