#!/bin/bash

# SPDX-FileCopyrightText: 2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

# Belt-and-suspenders helper script to stop all processes related to Samba.

set -u

EXECUTABLES_TO_STOP="\
    /usr/sbin/samba \
    /usr/sbin/smbd \
    /usr/sbin/nmbd \
    /usr/sbin/winbindd \
    /usr/libexec/samba/* \
    /usr/lib/heimdal-servers/kdc \
    /usr/lib/heimdal-servers/kpasswdd \
"

for executable in $EXECUTABLES_TO_STOP ; do
    start-stop-daemon --stop --retry TERM/10/KILL/5 --quiet --exec "${executable}" 2>/dev/null
    case "$?" in
        1)
            # As expected, process didn't exist.
            ;;
        0)
            >&2 echo "Process ${executable} was still running, has been stopped."
            ;;
        2)
            >&2 echo "Process ${executable} was still running, and couldn't be stopped."
            ;;
        *)
            >&2 echo "Error trying to stop process ${executable}."
            ;;
    esac
done

rm -f /run/samba/*.pid

exit 0
