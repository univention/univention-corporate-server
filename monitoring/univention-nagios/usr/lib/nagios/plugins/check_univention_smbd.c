/*
 * SPDX-FileCopyrightText: 2026-2027 Univention GmbH
 * SPDX-License-Identifier: AGPL-3.0-only
 */

#define _GNU_SOURCE
#include <grp.h>
#include <signal.h>
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>

enum { STATE_UNKNOWN = 3 };

static const char command[] =
    "/usr/lib/nagios/plugins/check_univention_smbd_script";
static char *const env[]
    = { "PATH=/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL=C", NULL };

int main (int argc __attribute__ ((unused)), char **argv)
{
    if (geteuid () != 0) {
            fputs ("SMB check helper is not running with root privileges\n",
                   stderr);
            return STATE_UNKNOWN;
    }
    if (setgroups (0, NULL) < 0 || setgid (0) < 0 || setuid (0) < 0
        || chdir ("/") < 0) {
            perror ("Cannot initialize privileged SMB check");
            return STATE_UNKNOWN;
    }
    umask (077);

    // Do not inherit caller-supplied descriptors or a blocked timeout signal.
    sigset_t signals;
    sigemptyset (&signals);
    if (close_range (3, ~0U, 0) < 0
        || sigprocmask (SIG_SETMASK, &signals, NULL) < 0) {
            perror ("Cannot initialize SMB check process");
            return STATE_UNKNOWN;
    }

    execve (command, argv, env);
    perror ("Cannot start SMB check");
    return STATE_UNKNOWN;
}
