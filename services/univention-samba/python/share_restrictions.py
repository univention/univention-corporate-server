#!/usr/bin/python3
#
# Univention Samba
#  this script creates samba configurations from ucr values
#
# SPDX-FileCopyrightText: 2004-2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only


import os
import re
import shlex
import subprocess
import sys
from configparser import ConfigParser, Error as ConfigParserError
from urllib.parse import quote

from univention.config_registry import ConfigRegistry


# defaults
ucr = ConfigRegistry()

# global hashes
shares = {}
globals = {}
printers = {}

ucr.load()


class Restrictions(dict):
    INVALID_USERS = 'invalid users'
    VALID_USERS = 'valid users'
    HOSTS_DENY = 'hosts deny'
    HOSTS_ALLOW = 'hosts allow'

    def __init__(self, name):
        dict.__init__(self, {
            Restrictions.INVALID_USERS: None,
            Restrictions.VALID_USERS: None,
            Restrictions.HOSTS_DENY: None,
            Restrictions.HOSTS_ALLOW: None,
        })
        self.name = name
        self.ucr = False

    def _add(self, key, value):
        if not isinstance(value, tuple | list | set):
            value = [value]
        value = ['"%s"' % x if ' ' in x else x for x in value]
        if self[key] is None:
            self[key] = set(value)
        else:
            self[key].update(value)

    @property
    def invalid_users(self):
        return self[Restrictions.INVALID_USERS]

    @invalid_users.setter
    def invalid_users(self, value):
        self._add(Restrictions.INVALID_USERS, value)

    @property
    def valid_users(self):
        return self[Restrictions.VALID_USERS]

    @valid_users.setter
    def valid_users(self, value):
        self._add(Restrictions.VALID_USERS, value)

    @property
    def hosts_deny(self):
        return self[Restrictions.HOSTS_DENY]

    @hosts_deny.setter
    def hosts_deny(self, value):
        self._add(Restrictions.HOSTS_DENY, value)

    @property
    def hosts_allow(self):
        return self[Restrictions.HOSTS_ALLOW]

    @hosts_allow.setter
    def hosts_allow(self, value):
        self._add(Restrictions.HOSTS_ALLOW, value)


class Share(Restrictions):
    pass


class Printer(Restrictions):

    def __init__(self, name):
        Restrictions.__init__(self, name)
        self['smbname'] = None

    @property
    def smbname(self):
        return self['smbname']

    @smbname.setter
    def smbname(self, name):
        self['smbname'] = name


def read_samba_config(filename):
    """
    Parse a Samba share/printer configuration file.

    Samba options may contain colons (VFS module parameters like
    `recycle:repository`), may contain `%` substitution variables and may be
    repeated (the last one wins), so only `=` is used as delimiter, interpolation
    is disabled and duplicates are tolerated.
    Returns `None` if the file cannot be parsed.
    """
    cfg = ConfigParser(delimiters=('=',), interpolation=None, strict=False)
    try:
        cfg.read(filename)
    except ConfigParserError as exc:
        print('Ignoring unparsable Samba configuration %s: %s' % (filename, exc), file=sys.stderr)
        return None
    return cfg


class ShareConfiguration:
    SHARES_DIR = '/etc/samba/local.config.d'
    SHARES_UDM_DIR = '/etc/samba/shares.conf.d'
    PRINTERS_UDM_DIR = '/etc/samba/printers.conf.d'
    POSTFIX = '.local.config.conf'
    PREFIX = 'printer.'
    INCLUDE_CONF = '/etc/samba/local.config.conf'
    GLOBAL_CONF = '/etc/samba/local.config.d/global.local.config.conf'
    CUPS_CONF = '/etc/cups/printers.conf'
    LPSTAT = '/usr/bin/lpstat'

    def __init__(self):
        self._shares = {}
        self._globals = {}
        self._printers = {}

    def delete(self):
        """delete all conf's in SHARES_DIR and INCLUDE_CONF"""
        if not os.path.isdir(ShareConfiguration.SHARES_DIR):
            os.makedirs(ShareConfiguration.SHARES_DIR)
        if os.path.isfile(ShareConfiguration.INCLUDE_CONF):
            os.remove(ShareConfiguration.INCLUDE_CONF)
        if os.path.isfile(ShareConfiguration.GLOBAL_CONF):
            os.remove(ShareConfiguration.GLOBAL_CONF)

        for item in os.listdir(ShareConfiguration.SHARES_DIR):
            filename = os.path.join(ShareConfiguration.SHARES_DIR, item)
            if os.path.isfile(filename) and filename.endswith(ShareConfiguration.POSTFIX):
                os.remove(filename)

    def read_shares(self):
        """get invalid user from samba share conf"""
        if not os.path.isdir(ShareConfiguration.SHARES_UDM_DIR):
            return

        for filename in os.listdir(ShareConfiguration.SHARES_UDM_DIR):
            filename = os.path.join(ShareConfiguration.SHARES_UDM_DIR, filename)
            cfg = read_samba_config(filename)
            if cfg is None:
                continue
            try:
                share = Share(cfg.sections()[0])
            except IndexError:
                continue

            if cfg.has_option(share.name, Restrictions.INVALID_USERS):
                share.invalid_users = shlex.split(cfg.get(share.name, Restrictions.INVALID_USERS))
            if cfg.has_option(share.name, Restrictions.HOSTS_DENY):
                share.hosts_deny = shlex.split(cfg.get(share.name, Restrictions.HOSTS_DENY))

            self._shares[share.name] = share

    def _get_cups_printers(self):
        """
        Ask the local CUPS scheduler for its printers.

        `/etc/cups/printers.conf` is written by cupsd only delayed
        (`DirtyCleanInterval`), so right after a printer has been added or removed
        via `lpadmin` it still contains the old state.
        Returns `None` if the scheduler cannot be queried.
        """
        try:
            proc = subprocess.run(
                [ShareConfiguration.LPSTAT, '-h', 'localhost', '-p'],
                env=dict(os.environ, LC_ALL='C'),
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return None

        if proc.returncode != 0:
            if 'No destinations added' in proc.stderr:
                return []
            return None

        return [line.split()[1] for line in proc.stdout.splitlines() if line.startswith('printer ') and len(line.split()) > 1]

    def _read_cups_printers_conf(self):
        printers = []
        if os.path.isfile(ShareConfiguration.CUPS_CONF):
            reg_cups = re.compile(r'\s*<Printer\s+([^>]+)>')

            with open(ShareConfiguration.CUPS_CONF) as fd:
                for line in fd.readlines():
                    m_cups = reg_cups.match(line)
                    if m_cups:
                        printers.append(m_cups.group(1).strip())
        return printers

    def read_printers(self):
        """get invalid/valid users from cups and samba config"""
        # read CUPS configuration
        cups_printers = self._get_cups_printers()
        if cups_printers is None:
            cups_printers = self._read_cups_printers_conf()

        for name in cups_printers:
            prt = Printer(name)
            self._printers[prt.name] = prt

        # samba
        if not os.path.exists(ShareConfiguration.PRINTERS_UDM_DIR):
            return

        for filename in os.listdir(ShareConfiguration.PRINTERS_UDM_DIR):
            cfg = read_samba_config(os.path.join(ShareConfiguration.PRINTERS_UDM_DIR, filename))
            if cfg is None:
                continue
            try:
                prt_name = cfg.sections()[0]
            except IndexError:
                continue

            prt = None
            if prt_name in self._printers:
                prt = self._printers[prt_name]
            else:
                if cfg.has_option(prt_name, 'printer name'):
                    cups_name = cfg.get(prt_name, 'printer name')
                    if cups_name in self._printers:
                        prt = self._printers[cups_name]
                        prt.smbname = prt_name

            if prt is None:
                continue

            if cfg.has_option(prt_name, Restrictions.INVALID_USERS):
                prt.invalid_users = shlex.split(cfg.get(prt_name, Restrictions.INVALID_USERS))
            if cfg.has_option(prt_name, Restrictions.VALID_USERS):
                prt.valid_users = shlex.split(cfg.get(prt_name, Restrictions.VALID_USERS))
            if cfg.has_option(prt_name, Restrictions.HOSTS_DENY):
                prt.hosts_deny = shlex.split(cfg.get(prt_name, Restrictions.HOSTS_DENY))

    def _set_invalids(self, value, share, group):
        if share and group and value.lower() in ('true', 'yes', '1'):
            if share not in self._shares:
                self._shares[share] = Share(share)

            self._shares[share].ucr = True
            self._shares[share].invalid_users = '@' + group

    def _set_denied_hosts(self, value, share):
        if share not in self._shares:
            self._shares[share] = Share(share)

        self._shares[share].ucr = True
        self._shares[share].hosts_deny = shlex.split(value)

    def _set_printmode_group(self, mode, group):
        if mode not in ('none', 'all'):
            return

        group = "@" + group
        for prt in self._printers.values():
            prt.ucr = True
            if mode == 'none':
                prt.invalid_users = group
            else:
                prt.valid_users = group

    def _set_printmode_hosts(self, hosts, mode):
        if mode not in ('none', 'all'):
            return

        hosts = hosts.split(' ')
        for prt in self._printers.values():
            prt.ucr = True
            if mode == "none":
                prt.hosts_deny = hosts
            else:
                prt.hosts_allow = hosts

    def _set_othershares(self, value, group):
        """
        append group to invalid users for all shares, except shares
        group (the groupname) and marktplatz
        """
        if not group or value.lower() not in ('true', 'yes', '1'):
            return

        for share in self._shares.values():
            if share.name in (group, 'marktplatz', 'homes'):
                continue

            share.invalid_users = '@' + group
            share.ucr = True

    def _set_othershares_hosts(self, value):
        if not value:
            return

        for share in self._shares.values():
            if share.name in ('marktplatz', 'homes'):
                continue
            share.hosts_deny = shlex.split(value)
            share.ucr = True

    # set global options to -> globals
    def _set_globals(self, value, option):
        if option and value:
            self._globals[option] = value

    # set share options to -> shares
    def _set_options(self, value, share, option):
        if share and option and value:
            if share not in self._shares:
                return
            if option not in self._shares[share]:
                self._shares[share][option] = set()
            self._shares[share].ucr = True
            self._shares[share][option].add(value)

    # parse ucr
    def read_ucr(self):
        _map = {
            "options": (re.compile(r'samba/share/([^\/]+)/options/(.*)'), self._set_options),
            "globals": (re.compile('samba/global/options/(.*)'), self._set_globals),
            "hosts": (re.compile(r'samba/share/([^\/]+)/hosts/deny'), self._set_denied_hosts),
            "users": (re.compile(r'samba/share/([^\/]+)/usergroup/([^\/]+)/invalid'), self._set_invalids),
            "printmode_groups": (re.compile(r'samba/printmode/usergroup/(.*)'), self._set_printmode_group),
            "printmode_hosts": (re.compile('samba/printmode/hosts/(.*)'), self._set_printmode_hosts),
            "othershares": (re.compile(r'samba/othershares/usergroup/([^\/]+)/invalid'), self._set_othershares),
            "othershares_hosts": (re.compile('samba/othershares/hosts/deny'), self._set_othershares_hosts),
        }

        for key in ucr.keys():
            for regex, func in _map.values():
                match = regex.match(key)
                if match:
                    func(ucr[key], *match.groups())

    def read(self):
        # get available cups samba printers and valid/invalid users
        self.read_printers()

        # get invalid users for shares from samba config
        self.read_shares()

        # get ucr options
        self.read_ucr()

    def write(self):
        includes = set()

        self.delete()

        # write conf file with global options
        if self.globals:
            with open(ShareConfiguration.GLOBAL_CONF, 'w') as fd:
                fd.write("[global]\n")
                fd.write(''.join('%s = %s\n' % item for item in self.globals.items()))

            includes.add('include = %s' % ShareConfiguration.GLOBAL_CONF)

        # write share configs files with options and invalid users
        for share in self._shares.values():
            # write share conf only if we have ucr settings
            if not share.ucr:
                continue
            share_filename = os.path.join(ShareConfiguration.SHARES_DIR, quote(share.name, safe='') + ShareConfiguration.POSTFIX)
            with open(share_filename, "w") as fd:
                fd.write("[" + share.name + "]\n")
                for option in share:
                    if share[option] is None:
                        continue
                    fd.write('%s = ' % option)
                    fd.write(' '.join(share[option]))
                    fd.write('\n')
            includes.add('include = %s' % share_filename)

        # write print share configs
        for prt in self._printers.values():
            # write prin share conf only if we have a proper ucr setting
            if not prt.ucr:
                continue

            filename = os.path.join(ShareConfiguration.SHARES_DIR, ShareConfiguration.PREFIX + prt.name + ShareConfiguration.POSTFIX)
            includes.add('include = %s' % filename)

            with open(filename, 'w') as fd:
                if not prt.smbname:
                    fd.write('[%s]\n' % prt.name)
                else:
                    fd.write('[%s]\n' % prt.smbname)
                    fd.write('printer name = %s\n' % prt.name)
                    fd.write('path = /tmp\n')
                    fd.write('guest ok = yes\n')
                    fd.write('printable = yes\n')

                for option in (Restrictions.VALID_USERS, Restrictions.INVALID_USERS, Restrictions.HOSTS_DENY, Restrictions.HOSTS_ALLOW):
                    if option in prt and prt[option] is not None:
                        fd.write('%s = ' % option)
                        fd.write(' '.join(prt[option]))
                        fd.write('\n')

        # all include statements go to this file (create file een if there is no include
        with open(ShareConfiguration.INCLUDE_CONF, 'w') as f:
            f.write('\n'.join(includes) + '\n')

    @property
    def globals(self):
        return self._globals

    @property
    def shares(self):
        return self._shares

    @property
    def printers(self):
        return self._printers


if __name__ == '__main__':
    cfg = ShareConfiguration()
    cfg.read()
    print(cfg.globals)
    print(cfg.shares)
    print(cfg.printers)
    cfg.write()
