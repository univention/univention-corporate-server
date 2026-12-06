#!/usr/bin/python3
#
# Univention App Center
#  univention-app module for configuring an app
#
# SPDX-FileCopyrightText: 2015-2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only
#

from argparse import SUPPRESS, HelpFormatter
from tempfile import NamedTemporaryFile

from univention.appcenter.actions import StoreAppAction, UniventionAppAction
from univention.appcenter.actions.install_base import StoreConfigAction
from univention.appcenter.exceptions import ConfigureFailed
from univention.appcenter.settings import FileSetting, PasswordSetting, SettingValueError
from univention.appcenter.ucr import ucr_save
from univention.appcenter.utils import app_is_running, get_locale


class Configure(UniventionAppAction):
    """Configures an application."""

    help = 'Configure an app'

    def setup_parser(self, parser):
        parser.formatter_class = PatchedHelpFormatter
        parser.add_argument('app', action=StoreAppAction, help='The ID of the App that shall be configured')
        parser.add_argument('--list', action='store_true', help='List all configuration options as well as their current values')
        parser.add_argument('--set', nargs='+', action=StoreConfigAction, metavar='KEY=VALUE', dest='set_vars', help='Sets the configuration variable. Example: --set some/variable=value some/other/variable="value 2"')
        parser.add_argument('--unset', nargs='+', action='append', metavar='KEY', help='Unsets the configuration variable. Example: --unset some/variable')
        parser.add_argument('--run-script', choices=['settings', 'install', 'upgrade', 'remove', 'no'], default='settings', help='Run configuration script to support a specific action - or not at all. Default: %(default)s')
        parser.add_argument('--scope', choices=['inside', 'outside'], help=SUPPRESS)

    def main(self, args):
        if args.list:
            inside_readable = not args.app.docker or app_is_running(args.app)
            if args.app.is_installed() and not inside_readable:
                self.warn('%s is not running. Settings stored inside the container cannot be read.' % args.app)
            for setting in args.app.get_settings():
                if args.app.is_installed() and not inside_readable and not setting.is_outside(args.app):
                    value = '<unknown>'
                else:
                    value = setting.get_value(args.app, preserve_unset=True)
                    if value is not None:
                        if isinstance(setting, FileSetting):
                            value = 'File %s contains %s bytes' % (setting.filename, len(value))
                        elif isinstance(setting, PasswordSetting):
                            value = '********'
                        else:
                            value = repr(value)
                    else:
                        value = '<unset>'
                        try:
                            initial_value = setting.get_initial_value(args.app)
                        except SettingValueError:
                            initial_value = None
                        if initial_value is not None:
                            if isinstance(setting, FileSetting):
                                value = '%s [initial value: %s bytes]' % (value, len(initial_value))
                            elif isinstance(setting, PasswordSetting):
                                value = '%s [initial value: ********]' % (value,)
                            else:
                                value = '%s [initial value: %r]' % (value, initial_value)
                self.log('%s: %s (%s)' % (setting.name, value, setting.description))
        else:
            self.log('Configuring %s' % args.app)
            set_vars = (args.set_vars or {}).copy()
            for keys in (args.unset or []):
                for key in keys:
                    set_vars[key] = None
            self._set_config(args.app, set_vars, args)

    @classmethod
    def list_config(cls, app):
        # DEPRECATED. remove after 4.x!
        variables = []
        settings = app.get_settings()
        for setting in settings:
            variable = setting.to_dict()
            variable['id'] = setting.name
            try:
                variable['value'] = setting.get_value(app)
            except SettingValueError:
                variable['value'] = setting.get_initial_value(app)
            variable['advanced'] = False
            variables.append(variable)
        return variables

    def _set_config(self, app, set_vars, args):
        settings = app.get_settings()
        other_settings = {}
        together_config_settings = {}
        for key, value in set_vars.items():
            for setting in settings:
                if setting.name == key:
                    if not args.scope or args.scope in setting.scope:
                        try:
                            setting.set_value_together(app, value, together_config_settings)
                        except SettingValueError as exc:
                            raise ConfigureFailed(app.name, exc)
                    break
            else:
                other_settings[key] = value
        if together_config_settings.get('outside'):
            ucr_save(together_config_settings['outside'])
        if together_config_settings.get('inside'):
            other_settings.update(together_config_settings['inside'])
        if other_settings:
            self._set_config_via_tool(app, other_settings)
        if args.run_script != 'no':
            self._run_configure_script(app, args.run_script)

    def _set_config_via_tool(self, app, set_vars):
        ucr_save(set_vars)

    def _run_configure_script(self, app, action):
        ext = 'configure_host'
        with NamedTemporaryFile('r') as error_file:
            kwargs = {}
            kwargs['version'] = app.version
            kwargs['error_file'] = error_file.name
            locale = get_locale()
            if locale:
                kwargs['locale'] = locale
            success = self._call_cache_script(app, ext, action, **kwargs)
            if success is False:
                for line in error_file:
                    self.fatal(line)
            return success


class PatchedHelpFormatter(HelpFormatter):
    def _format_usage(self, *args, **kwargs):
        usage = super()._format_usage(*args, **kwargs)

        return usage.replace(' app\n\n', ' ').replace('[-h]', '[-h] app').rstrip()
