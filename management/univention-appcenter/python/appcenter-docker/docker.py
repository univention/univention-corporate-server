#!/usr/bin/python3
#
# Univention App Center
#  appcenter docker glue
#
# SPDX-FileCopyrightText: 2015-2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only
#

import http.client
import os
import os.path
import shlex
import shutil
import ssl
import sys
import time
import urllib.error
import urllib.request
from base64 import b64encode
from contextlib import contextmanager
from ipaddress import IPv4Address, IPv4Network
from json import loads
from subprocess import CalledProcessError, call, check_output
from tempfile import NamedTemporaryFile

import docker
from ruamel import yaml
from ruamel.yaml import YAML

from univention.appcenter.app_cache import Apps
from univention.appcenter.exceptions import DockerCouldNotStartContainer, DockerImagePullFailed
from univention.appcenter.log import get_base_logger
from univention.appcenter.ucr import ucr_get, ucr_is_true, ucr_run_filter, ucr_save
from univention.appcenter.utils import (
    app_ports, app_ports_with_protocol, call_process, call_process2, mkdir, shell_safe, unique, urlopen,
)
from univention.config_registry import interfaces


_logger = get_base_logger().getChild('docker')

DOCKER_READ_USER_CRED = {
    'username': 'ucs',
    'password': 'readonly',
}


def yaml_rt():
    yaml_rt = YAML(typ='rt')
    yaml_rt.preserve_quotes = True
    yaml_rt.allow_unicode = True
    return yaml_rt


class DockerImageVerificationFailedChecksum(Exception):
    def __init__(self, appcenter_hash, manifest_hash):
        reason = 'Manifest checksum mismatch: %r != %r' % (appcenter_hash, manifest_hash)
        super().__init__(reason)


class DockerInspectCallFailed(Exception):
    pass


def inspect(name):
    # name can be any value that docker inspect accepts
    # e.g. container name or id
    out = check_output(['docker', 'inspect', str(name)])
    out = out.decode('utf-8')
    return loads(out)[0]


def inspect_with_retry(container, retries=3):
    # container can be any value that docker inspect accepts
    # e.g. container name or id
    for _i in range(retries):
        exc = None
        try:
            return inspect(container)
        except Exception as e:
            _logger.warning("Inspect for container %s failed: %s", container, e)
            exc = e
            time.sleep(5)
    raise DockerInspectCallFailed(f'Inspect for container {container} failed after {retries} retries: {exc}')


def login(hub, with_license):
    if with_license:
        username = password = ucr_get('uuid/license')
    else:
        username, password = DOCKER_READ_USER_CRED['username'], DOCKER_READ_USER_CRED['password']
    return call(['docker', 'login', '-u', username, '-p', password, hub])


def access(image):
    if '/' not in image:
        return True
    hub, image_name = image.split('/', 1)
    if ':' in image_name:
        image_name, image_tag = image_name.split(':', 1)
    else:
        image_tag = 'latest'
    url = 'https://%s/v2/%s/manifests/%s' % (hub, image_name, image_tag)
    username = password = ucr_get('uuid/license')
    auth = b64encode(('%s:%s' % (username, password)).encode('utf-8')).decode('ascii')
    request = urllib.request.Request(url, headers={'Authorization': 'Basic %s' % auth})  # noqa: S310
    try:
        urlopen(request)
    except urllib.error.HTTPError as exc:
        if exc.getcode() == 401:
            return False
        else:
            return False  # TODO:
    except (urllib.error.URLError, ssl.CertificateError, http.client.BadStatusLine):
        return False  # TODO:
    else:
        return True


def ps(only_running=True):
    args = ['docker', 'ps', '--no-trunc=true']
    if not only_running:
        args.append('--all')
    out = check_output(args)
    return out.decode('utf-8')


def execute_with_output(container, args, tty=None):
    docker_exec = ['docker', 'exec', '-u', 'root']
    if tty is None:
        tty = sys.stdin.isatty()
    if tty:
        docker_exec.append('-it')
    args = [*docker_exec, container, *args]
    out = check_output(args)
    return out.decode('utf-8')


def execute_with_process(container, args, logger=None, tty=None):
    if logger is None:
        logger = _logger
    docker_exec = ['docker', 'exec', '-u', 'root']
    if tty is None:
        tty = sys.stdin.isatty()
    if tty:
        docker_exec.append('-it')
    args = [*docker_exec, container, *args]
    return call_process(args, logger)


def create(image, command, hostname=None, ports=None, volumes=None, env_file=None, args=None):
    _args = []
    if hostname:
        _args.extend(['--hostname', hostname])
    if env_file:
        _args.extend(['--env-file', env_file])
    if ports:
        for port in ports:
            _args.extend(['-p', port])
    for volume in volumes:
        _args.extend(['-v', volume])
    if args:
        _args.extend(args)
    _args.append(image)
    if command:
        _args.extend(command)
    args = ['docker', 'create', *_args]
    return call_process2(args)


def rmi(*images):
    _logger.debug('Removing image: %s', ', '.join(images))
    return call(['docker', 'rmi', *list(images)])


def rm(container):
    return call(['docker', 'rm', container])


def stop(container):
    return call(['docker', 'stop', container])


def commit(container, new_base_image):
    args = ['docker', 'commit', container, new_base_image]
    out = check_output(args)
    return out.decode('utf-8')


def docker_logs(container, logger=None):
    args = ['docker', 'logs', container]
    _ret, out = call_process2(args, logger=logger)
    return out


def dockerd_logs(logger=None):
    args = ['journalctl', '-n', '20', '-o', 'short', '/usr/bin/dockerd']
    _ret, out = call_process2(args, logger=logger)
    return out


def docker_cp(src, dest, logger=None, followlink=False):
    args = ['docker', 'cp']
    if followlink is True:
        args.append('-L')
    args.append(src)
    args.append(dest)
    return call_process2(args, logger=logger)


def docker_get_existing_subnets():
    try:
        client = docker.from_env()
        networks = client.networks.list()
        subnets = []
        for network in networks:
            for config in network.attrs['IPAM']['Config']:
                subnets.append(IPv4Network(config['Subnet'], False))
        return subnets
    except docker.errors.APIError as exc:
        _logger.warning('Could not get existing subnets: %s', exc)
        return []


def _get_host_networks():
    networks = []
    for _name, iface in interfaces.Interfaces().ipv4_interfaces:
        if 'address' in iface and 'netmask' in iface:
            try:
                networks.append(IPv4Network(f'{iface["address"]}/{iface["netmask"]}', False))
            except ValueError:
                continue
    return networks


def _parse_compose_port(entry):
    """
    Parse one entry of the `ports` of a compose service.

    :returns: `(container_port, host_ip, host_port, protocol)`; `host_ip` and `protocol` may be None.
    :raises ValueError: for entries the App Center cannot handle, such as port ranges.
    """
    try:
        if isinstance(entry, dict):
            container_port = int(entry['target'])
            host_port = int(entry.get('published', container_port))
            return container_port, entry.get('host_ip'), host_port, entry.get('protocol')
        port, _, protocol = str(entry).partition('/')
        host_ip, host_port, container_port = [None, None, *port.rsplit(':', 2)][-3:]
        container_port = int(container_port)
        return container_port, host_ip, int(host_port or container_port), protocol or None
    except (KeyError, TypeError, ValueError):
        raise ValueError(f'Unsupported port mapping: {entry}') from None


def _format_compose_port(container_port, host_ip, host_port, protocol):
    port = f'{host_port}:{container_port}'
    if host_ip:
        port = f'{host_ip}:{port}'
    if protocol:
        port = f'{port}/{protocol}'
    return port


class Docker:

    def __init__(self, app, logger=None):
        self.app = app
        self.logger = logger or _logger
        self.container = ucr_get(self.app.ucr_container_key)
        self._root_dir = None
        self.env_file_created = None

    def inspect_image(self):
        return inspect(self.image)

    def inspect_container(self):
        if self.container:
            return inspect(self.container)
        return None

    @property
    def root_dir(self):
        if self._root_dir is None:
            try:
                self._root_dir = self.inspect_container()['GraphDriver']['Data']['MergedDir']
            except KeyError:
                # old docker (4.1). maybe containers are still running?
                self._root_dir = os.path.join('/var/lib/docker/overlay', self.container, 'merged')
        return self._root_dir

    @property
    def image(self):
        return self.app.get_docker_image_name()

    def exists(self):
        return self._find_container(only_running=False)

    def is_running(self):
        return self._find_container(only_running=True)

    def _find_container(self, only_running):
        if self.container:
            try:
                out = ps(only_running=only_running)
            except CalledProcessError:
                return False
            else:
                for line in out.splitlines():
                    if line.startswith(self.container):
                        return True
        return False

    def pull(self):
        self.logger.info('Downloading app image %s', self.image)
        try:
            hub, _image_name = self.image.split('/', 1)
        except ValueError:
            pass
        else:
            if '.' in hub:
                retcode = login(hub, with_license=self.app.install_permissions)
                if retcode != 0:
                    _logger.warning('Could not login to %s. You may not be able to pull the image from the repository!', hub)
        ret, out = call_process2(['docker', 'pull', self.image], logger=_logger)
        if ret != 0:
            raise DockerImagePullFailed(image=self.image, out=out, code=ret)

    def setup_docker_files(self):
        # only needed for MultiDocker
        pass

    @contextmanager
    def tmp_file(self):
        path = self.path()
        if not path:
            yield None
        else:
            tmp_dir = os.path.join(path, 'var', 'univention', 'tmp')
            if not os.path.isdir(tmp_dir):
                os.makedirs(tmp_dir)
            tmp_file = NamedTemporaryFile(dir=tmp_dir)
            os.chmod(tmp_file.name, 0o622)  # world writable for containers not using root as user
            tmp_file.container_path = tmp_file.name[len(path) - 1:]
            try:
                yield tmp_file
            finally:
                tmp_file.close()

    def execute_with_output(self, *args, **kwargs):
        args = list(args)
        for key, value in kwargs.items():
            args.extend(['--%s' % key, value])
        return execute_with_output(self.container, args)

    def execute(self, *args, **kwargs):
        args = list(args)
        logger = kwargs.pop('_logger', self.logger)
        logger = logger.getChild('container.%s' % self.container[:4])
        tty = kwargs.pop('_tty', None)
        logger.debug('Using container.%s for container %s', self.container[:4], self.container)
        for key, value in kwargs.items():
            args.extend(['--%s' % key.replace('_', '-'), value])
        return execute_with_process(self.container, args, logger=logger, tty=tty)

    def path(self, filename=''):
        if self.container is None:
            return
        filename = filename.removeprefix('/')
        return os.path.join(self.root_dir, filename)

    def ucr_filter_env_file(self, env):
        env_file = os.path.join(self.app.get_data_dir(), '..', self.app.id + '.env')
        # remove old env file
        try:
            os.remove(env_file)
        except OSError:
            pass
        # create new env file
        fd = os.open(env_file, os.O_RDWR | os.O_CREAT)
        os.chmod(env_file, 0o400)
        with os.fdopen(fd, 'w') as outfile:
            # env variables from appcenter
            for key, value in env.items():
                if value is None:
                    continue
                if self.app.docker_ucr_style_env:
                    outfile.write('%s=%s\n' % (shell_safe(key), value))
                outfile.write('%s=%s\n' % (shell_safe(key).upper(), value))
            # appcenter env file
            if os.path.exists(self.app.get_cache_file('env')):
                with open(self.app.get_cache_file('env')) as infile:
                    outfile.write(ucr_run_filter(infile.read(), env))
                    outfile.write('\n')
        return env_file

    def create(self, hostname, env):
        ports = []
        for app_id, container_port, host_port, protocol in app_ports_with_protocol():
            if app_id == self.app.id:
                port_definition = '%d:%d/%s' % (host_port, container_port, protocol)
                ports.append(port_definition)
        volumes = set(self.app.docker_volumes[:])
        for app_volume in [self.app.get_data_dir(), self.app.get_conf_dir()]:
            app_volume = '%s:%s' % (app_volume, app_volume)
            volumes.add(app_volume)
        if self.app.host_certificate_access:
            cert_dir = '/etc/univention/ssl/%s.%s' % (ucr_get('hostname'), ucr_get('domainname'))
            cert_volume = '%s:%s:ro' % (cert_dir, cert_dir)
            volumes.add(cert_volume)
        volumes.add('/sys/fs/cgroup:/sys/fs/cgroup:ro')                     # systemd
        if ucr_is_true('appcenter/docker/container/proxy/settings', default=True) and os.path.isfile('/etc/apt/apt.conf.d/80proxy'):
            volumes.add('/etc/apt/apt.conf.d/80proxy:/etc/apt/apt.conf.d/81proxy:ro')  # apt proxy
        env_file = self.ucr_filter_env_file(env)
        command = None
        if self.app.docker_script_init:
            command = shlex.split(ucr_run_filter(self.app.docker_script_init))
        args = shlex.split(ucr_get(self.app.ucr_docker_params_key, ''))
        for tmpfs in self.app.docker_tmpfs:                                # systemd
            args.extend(["--tmpfs", tmpfs])
        seccomp_profile = "/etc/docker/seccomp-systemd.json"
        args.extend(["--security-opt", "seccomp:%s" % seccomp_profile])     # systemd
        args.extend(["-e", "container=docker"])                             # systemd
        ret, out = create(self.image, command, hostname, ports, volumes, env_file, args)
        if ret != 0:
            raise DockerCouldNotStartContainer(str(out))
        container = out.strip()
        if not container:
            raise DockerCouldNotStartContainer(str(out))
        ucr_save({self.app.ucr_container_key: container})
        self.container = container
        return container

    def commit(self, new_image_name):
        return commit(self.container, new_image_name)

    def stop(self):
        if self.container:
            return stop(self.container)

    def rm(self):
        if self.container:
            return rm(self.container)

    def rmi(self):
        image = self.image
        if image:
            return rmi(image)

    def logs(self):
        return docker_logs(self.container, logger=self.logger)

    def dockerd_logs(self):
        return dockerd_logs(logger=self.logger)

    def cp_to_container(self, src, dest, **kwargs):
        logger = kwargs.pop('_logger', self.logger)
        return docker_cp(src, self.container + ':' + dest, logger=logger, **kwargs)

    def cp_from_container(self, src, dest, **kwargs):
        logger = kwargs.pop('_logger', self.logger)
        return docker_cp(self.container + ':' + src, dest, logger=logger, **kwargs)

    def _get_app_network(self):
        _logger.debug('Getting network for %s', self.app)
        network = ucr_get(self.app.ucr_ip_key)
        if network and '/' in network:
            _logger.debug('Found %s', network)
            try:
                network = IPv4Network('%s' % (network,), False)
            except ValueError as exc:
                _logger.warning('Error using the network %s: %s', network, exc)
                return None
            else:
                return network
        appcenter_docker_compose_network_var = 'appcenter/docker/compose/network'
        docker0_net = IPv4Network('%s' % (ucr_get(appcenter_docker_compose_network_var, '172.16.1.1/16'),), False)
        gateway, netmask = docker0_net.exploded.split('/', 1)  # '172.16.1.1', '16'
        used_networks = []
        for _app in Apps().get_all_apps():
            if _app.id == self.app.id:
                continue
            ip = ucr_get(_app.ucr_ip_key)
            try:
                app_network = IPv4Network('%s' % (ip,), False)
            except ValueError:
                continue
            else:
                used_networks.append(app_network)
        used_networks.extend(docker_get_existing_subnets())
        # we also want to skip networks used by the host.
        # the host might include networks in the appcenter/docker/compose/network range
        used_networks.extend(_get_host_networks())
        used_networks = set(used_networks)
        app_network_prefix_len = 24
        prefixlen_diff = 24 - int(netmask)
        if prefixlen_diff <= 0:
            _logger.warning('The configured network (%s) must be larger than /%s to allocate app subnets. Please adjust %s', docker0_net, app_network_prefix_len, appcenter_docker_compose_network_var)
            return None
        for network in docker0_net.subnets(prefixlen_diff):  # 172.16.1.1/24, 172.16.2.1/24, ..., 172.16.255.1/24
            _logger.debug('Testing %s', network)
            if IPv4Address('%s' % (gateway,)) in network:
                _logger.debug('Refusing due to "main subnet"')
                continue
            if any(app_network.overlaps(network) for app_network in used_networks):
                _logger.debug('Refusing due to range already used')
                continue
            return network
        _logger.warning('Failed to find a /%s in the docker compose network (%s). Please adjust %s', app_network_prefix_len, docker0_net, appcenter_docker_compose_network_var)

    def backup_run_file(self):
        pass


class MultiDocker(Docker):
    def pull(self):
        self.setup_docker_files()
        self.logger.info('Downloading app images')
        ret, out = call_process2(['docker-compose', '-p', self.app.id, 'pull'], cwd=self.app.get_compose_dir(), logger=_logger)
        if ret != 0:
            raise DockerImagePullFailed(image=self.image, out=out, code=ret)

    def setup_docker_files(self):
        self._setup_env()
        self._setup_yml(recreate=True)

    def _app_volumes(self):
        volumes = self.app.docker_volumes[:]
        for app_volume in [self.app.get_data_dir(), self.app.get_conf_dir()]:
            app_volume = '%s:%s' % (app_volume, app_volume)
            volumes.append(app_volume)
        if self.app.host_certificate_access:
            cert_dir = '/etc/univention/ssl/%s.%s' % (ucr_get('hostname'), ucr_get('domainname'))
            cert_volume = '%s:%s:ro' % (cert_dir, cert_dir)
            volumes.append(cert_volume)
        return unique(volumes)

    def _setup_yml(self, recreate, env=None):
        env = env or {}
        yml_file = self.app.get_compose_file('docker-compose.yml')
        yml_run_file = '%s.run' % yml_file
        if not recreate:
            if os.path.exists(yml_file):
                return
            elif os.path.exists(yml_run_file):
                shutil.move(yml_run_file, yml_file)
                return
        template_file = '%s.template' % yml_file
        mkdir(self.app.get_compose_dir())
        shutil.copy2(self.app.get_cache_file('compose'), template_file)
        with open(template_file) as fd:
            template = fd.read()
            content = ucr_run_filter(template, env)
        with open(yml_file, 'w') as fd:
            os.chmod(yml_file, 0o600)
            fd.write(content)
        _yaml = yaml_rt()
        with open(yml_file) as fd:
            content = _yaml.load(fd.read())
        container_def = content['services'][self.app.docker_main_service]
        volumes = container_def.get('volumes', [])
        for volume in self._app_volumes():
            if volume not in volumes:
                volumes.append(volume)
        container_def['volumes'] = volumes
        exposed_ports = {}
        used_ports = {}
        long_ports = {}
        prots = {}
        ip_addresses = None
        if 'networks' not in content:
            network = self._get_app_network()
            if network:
                content['networks'] = {
                    'appcenter_net': {
                        'ipam': {
                            'driver': 'default',
                            'config': [{'subnet': network.compressed}],
                        },
                    },
                }
                ucr_save({self.app.ucr_ip_key: str(network)})
                ip_addresses = network.hosts()  # iterator!
                next(ip_addresses)  # first one for docker gateway
        for service_name, service in content['services'].items():
            exposed_ports[service_name] = (int(port) for port in service.get('expose', []))
            used_ports[service_name] = {}
            long_ports[service_name] = {}
            seen = set()
            for port in service.get('ports', []):
                container_port, host_ip, host_port, prot = _parse_compose_port(port)
                # used_ports holds one mapping per container port
                if (container_port, prot or 'tcp') in seen:
                    raise ValueError(f'Duplicate port mapping: {port}')
                seen.add((container_port, prot or 'tcp'))
                used_ports[service_name][container_port] = (host_ip, host_port)
                if prot:
                    prots[container_port] = prot
                if isinstance(port, dict):
                    long_ports[service_name][container_port] = port
            if ip_addresses and not service.get('networks') and service.get('network_mode') != 'bridge':
                service['networks'] = {'appcenter_net': {'ipv4_address': str(next(ip_addresses))}}
        if 'environment' not in container_def:
            container_def['environment'] = {}
        if isinstance(container_def['environment'], list):
            for key, val in env.items():
                container_def['environment'].append(f'{key}={val}')
        else:
            container_def['environment'].update(env)
        for app_id, container_port, host_port in app_ports():
            if app_id != self.app.id:
                continue
            for service_name, ports in exposed_ports.items():
                if container_port in ports:
                    break
            else:
                for service_name, ports in used_ports.items():
                    if container_port in ports:
                        break
                else:
                    service_name = self.app.docker_main_service
            host_ip, _ = used_ports[service_name].get(container_port, (None, None))
            used_ports[service_name][container_port] = (host_ip, host_port)
        for service_name, ports in used_ports.items():
            content['services'][service_name]['ports'] = []
            for container_port, (host_ip, host_port) in ports.items():
                if container_port in long_ports[service_name]:
                    port = long_ports[service_name][container_port]
                    port['published'] = host_port
                else:
                    port = _format_compose_port(container_port, host_ip, host_port, prots.get(container_port))
                content['services'][service_name]['ports'].append(port)

        if self.env_file_created and self.app.docker_inject_env_file is not None:
            for service_name, service in content['services'].items():
                if (self.app.docker_inject_env_file == 'main' and service_name == self.app.docker_main_service) or (self.app.docker_inject_env_file == 'all'):
                    if service.get('env_file'):
                        if self.env_file_created not in service['env_file']:
                            service['env_file'].append(self.env_file_created)
                    else:
                        service['env_file'] = []
                        service['env_file'].append(self.env_file_created)
        _yaml = yaml_rt()
        with open(yml_file, 'w') as fd:
            _yaml.dump(content, fd)
        shutil.copy2(yml_file, yml_run_file)  # "backup"

    def _setup_env(self, env=None):
        if os.path.exists(self.app.get_cache_file('env')) and self.app.docker_inject_env_file:
            mkdir(self.app.get_compose_dir())
            env_file_name = f'{self.app.id}.env'
            env_file = os.path.join(self.app.get_compose_dir(), env_file_name)
            # remove old env file
            try:
                os.remove(env_file)
            except OSError:
                pass
            # create new env file
            fd = os.open(env_file, os.O_RDWR | os.O_CREAT)
            os.chmod(env_file, 0o400)
            with os.fdopen(fd, 'w') as outfile:
                with open(self.app.get_cache_file('env')) as infile:
                    outfile.write(ucr_run_filter(infile.read(), env))
                    outfile.write('\n')
            self.env_file_created = env_file_name

    def get_container_id(self, service_name=None):
        name = None
        yml_file = self.app.get_compose_file('docker-compose.yml')
        _yaml = yaml_rt()
        content = _yaml.load(open(yml_file))
        # name from yaml
        service_name = service_name or self.app.docker_main_service
        if service_name in content['services'] and content['services'][service_name].get('container_name'):
            name = content['services'][service_name]['container_name']
        else:
            # name from docker-compose ps
            ps = ''
            for _i in range(3):
                try:
                    # docker-compose ps -q gives a list of container IDs, one in each line,
                    # the output is not line-wrapped
                    ps = check_output(['docker-compose', '-p', self.app.id, 'ps', '-q'], cwd=self.app.get_compose_dir())
                    break
                except Exception as e:
                    _logger.warning("docker-compose ps for app %s failed: %s", self.app.id, e)
                    time.sleep(5)
            for container_id in ps.splitlines():
                container_id = container_id.decode('utf-8')
                try:
                    container_inspect = inspect_with_retry(container_id)
                except DockerInspectCallFailed as e:
                    _logger.warning("Fail: %s", e)
                    break
                container_name = container_inspect['Name']
                if f'_{service_name}_' in container_name:
                    return container_inspect['Id']
        # default
        if name is None:
            name = f'{self.app.id}_{service_name}_1'
        # get containert id
        try:
            insp = inspect_with_retry(name)
            return insp['Id']
        except DockerInspectCallFailed as e:
            _logger.warning("Fail: %s", e)
        return None

    def _get_main_service_container_id(self):
        return self.get_container_id(self.app.docker_main_service)

    def create(self, hostname, env):
        env = {k: yaml.scalarstring.DoubleQuotedScalarString(v) for k, v in env.items() if v is not None}
        if self.app.docker_ucr_style_env:
            env.update({shell_safe(k).upper(): v for k, v in env.items()})
        else:
            env = {shell_safe(k).upper(): v for k, v in env.items()}
        self._setup_env(env=env)
        self._setup_yml(recreate=True, env=env)
        ret, out_up = call_process2(['docker-compose', '-p', self.app.id, 'up', '-d', '--no-build', '--no-recreate'], cwd=self.app.get_compose_dir())
        if ret != 0:
            raise DockerCouldNotStartContainer(out_up)
        self.container = self._get_main_service_container_id()
        if self.container is None:
            try:
                out_ps = ps(only_running=True)
            except Exception as e:
                out_ps = str(e)
            raise DockerCouldNotStartContainer('could not find container for service %s! docker-ps: %s docker-compose: %s)' % (self.app.docker_main_service, out_ps, out_up))
        else:
            ucr_save({self.app.ucr_container_key: self.container})
            return self.container

    def start(self):
        self._setup_yml(recreate=False)
        return call_process(['docker-compose', '-p', self.app.id, 'start'], logger=self.logger, cwd=self.app.get_compose_dir()).returncode == 0

    def stop(self):
        self._setup_yml(recreate=False)
        return call_process(['docker-compose', '-p', self.app.id, 'stop'], logger=self.logger, cwd=self.app.get_compose_dir()).returncode == 0

    def restart(self):
        self._setup_yml(recreate=False)
        return call_process(['docker-compose', '-p', self.app.id, 'restart'], logger=self.logger, cwd=self.app.get_compose_dir()).returncode == 0

    def rm(self):
        ret = self.stop()
        ret = ret and call_process(['docker-compose', '-p', self.app.id, 'down', '--remove-orphans'], logger=self.logger, cwd=self.app.get_compose_dir()).returncode == 0
        return ret

    def rmi(self):
        images = []
        yml_file = self.app.get_compose_file('docker-compose.yml.bak')
        _yaml = yaml_rt()
        content = _yaml.load(open(yml_file))
        services = content.get('services', {})
        for service in services.values():
            image = service.get('image')
            if image not in images:
                images.append(image)
        if images:
            return rmi(*images)

    def backup_run_file(self):
        try:
            yml_file = self.app.get_compose_file('docker-compose.yml')
            yml_bak_file = '%s.bak' % yml_file
            shutil.copy2(yml_file, yml_bak_file)
        except OSError as exc:
            _logger.warning('Could not backup docker-compose.yml: %s', exc)
