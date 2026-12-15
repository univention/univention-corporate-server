#!/usr/bin/python3
# SPDX-FileCopyrightText: 2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

import json
import re
import textwrap
from ipaddress import IPv4Network
from unittest.mock import MagicMock, patch

import pytest


MODULE = 'univention.appcenter.docker'


@patch(f'{MODULE}.interfaces')
def test_get_host_networks_basic(mock_interfaces_mod):
    from univention.appcenter.docker import _get_host_networks

    iface = {'address': '172.16.54.1', 'netmask': '255.255.255.0'}
    mock_interfaces_mod.Interfaces.return_value.ipv4_interfaces = [('eth0', iface)]

    result = _get_host_networks()
    assert result == [IPv4Network('172.16.54.0/24')]


@patch(f'{MODULE}.interfaces')
def test_get_host_networks_multiple(mock_interfaces_mod):
    from univention.appcenter.docker import _get_host_networks

    iface1 = {'address': '172.16.2.1', 'netmask': '255.255.255.0'}
    iface2 = {'address': '10.0.0.5', 'netmask': '255.255.0.0'}
    mock_interfaces_mod.Interfaces.return_value.ipv4_interfaces = [
        ('eth0', iface1),
        ('eth1', iface2),
    ]

    result = _get_host_networks()
    assert result == [IPv4Network('172.16.2.0/24'), IPv4Network('10.0.0.0/16')]


@patch(f'{MODULE}.interfaces')
def test_get_host_networks_no_interfaces(mock_interfaces_mod):
    from univention.appcenter.docker import _get_host_networks

    mock_interfaces_mod.Interfaces.return_value.ipv4_interfaces = []

    result = _get_host_networks()
    assert result == []


@patch(f'{MODULE}.interfaces')
def test_get_host_networks_invalid_address(mock_interfaces_mod):
    from univention.appcenter.docker import _get_host_networks

    iface = {'address': 'not-an-ip', 'netmask': '255.255.255.0'}
    mock_interfaces_mod.Interfaces.return_value.ipv4_interfaces = [('eth0', iface)]

    result = _get_host_networks()
    assert result == []


def _make_docker_instance():
    """Create a Docker instance with a mocked app, without invoking __init__."""
    from univention.appcenter.docker import Docker

    instance = object.__new__(Docker)
    instance.app = MagicMock()
    instance.app.ucr_ip_key = 'appcenter/apps/testapp/ip'
    instance.app.id = 'testapp'
    instance.logger = MagicMock()
    return instance


@patch(f'{MODULE}.interfaces')
@patch(f'{MODULE}.docker_get_existing_subnets', return_value=[])
@patch(f'{MODULE}.Apps')
@patch(f'{MODULE}.ucr_get')
def test_get_app_network_skips_host_interface(mock_ucr_get, mock_apps, mock_subnets, mock_interfaces_mod):
    mock_ucr_get.side_effect = lambda key, default=None: {
        'appcenter/apps/testapp/ip': None,
        'appcenter/docker/compose/network': '172.16.1.1/16',
    }.get(key, default)
    mock_apps.return_value.get_all_apps.return_value = []

    iface = {'address': '172.16.2.1', 'netmask': '255.255.255.0'}
    mock_interfaces_mod.Interfaces.return_value.ipv4_interfaces = [('eth0', iface)]

    instance = _make_docker_instance()
    network = instance._get_app_network()

    assert network is not None
    assert network != IPv4Network('172.16.2.0/24')
    assert not network.overlaps(IPv4Network('172.16.2.0/24'))


@patch(f'{MODULE}.interfaces')
@patch(f'{MODULE}.docker_get_existing_subnets')
@patch(f'{MODULE}.Apps')
@patch(f'{MODULE}.ucr_get')
def test_get_app_network_skips_docker_and_host(mock_ucr_get, mock_apps, mock_subnets, mock_interfaces_mod):
    mock_ucr_get.side_effect = lambda key, default=None: {
        'appcenter/apps/testapp/ip': None,
        'appcenter/docker/compose/network': '172.16.1.1/16',
    }.get(key, default)
    mock_apps.return_value.get_all_apps.return_value = []
    mock_subnets.return_value = [IPv4Network('172.16.3.0/24')]

    iface = {'address': '172.16.2.1', 'netmask': '255.255.255.0'}
    mock_interfaces_mod.Interfaces.return_value.ipv4_interfaces = [('eth0', iface)]

    instance = _make_docker_instance()
    network = instance._get_app_network()

    assert network is not None
    assert not network.overlaps(IPv4Network('172.16.2.0/24'))
    assert not network.overlaps(IPv4Network('172.16.3.0/24'))


@patch(f'{MODULE}.interfaces')
@patch(f'{MODULE}.docker_get_existing_subnets', return_value=[])
@patch(f'{MODULE}.Apps')
@patch(f'{MODULE}.ucr_get')
def test_get_app_network_exhausted_by_host(mock_ucr_get, mock_apps, mock_subnets, mock_interfaces_mod):
    mock_ucr_get.side_effect = lambda key, default=None: {
        'appcenter/apps/testapp/ip': None,
        'appcenter/docker/compose/network': '172.16.1.1/16',
    }.get(key, default)
    mock_apps.return_value.get_all_apps.return_value = []

    # Host interface covers the entire /16 pool
    iface = {'address': '172.16.0.1', 'netmask': '255.255.0.0'}
    mock_interfaces_mod.Interfaces.return_value.ipv4_interfaces = [('eth0', iface)]

    instance = _make_docker_instance()
    network = instance._get_app_network()

    assert network is None


@pytest.mark.parametrize('entry,expected', [
    ('127.0.0.1:8180:8180/udp', (8180, '127.0.0.1', 8180, 'udp')),
    ('[::1]:8180:8180', (8180, '[::1]', 8180, None)),
    ({'target': 8180}, (8180, None, 8180, None)),
    ({'target': 8180, 'published': '40001', 'host_ip': '127.0.0.1'}, (8180, '127.0.0.1', 40001, None)),
])
def test_parse_compose_port(entry, expected):
    from univention.appcenter.docker import _parse_compose_port

    assert _parse_compose_port(entry) == expected


@pytest.mark.parametrize('entry', [
    '127.0.0.1:8000-8010:8000-8010',
    {'target': 8000, 'published': '8000-8010'},
    {'target': 8180, 'published': None},
    {'target': None},
])
def test_parse_compose_port_unsupported(entry):
    from univention.appcenter.docker import _parse_compose_port

    with pytest.raises(ValueError, match=re.escape(str(entry))):
        _parse_compose_port(entry)


def _setup_yml(tmp_path, template, ports=()):
    from univention.appcenter.docker import MultiDocker

    compose_dir = tmp_path / 'compose'
    cache_file = tmp_path / 'compose.cache'
    cache_file.write_text(template)
    instance = object.__new__(MultiDocker)
    instance.app = MagicMock()
    instance.app.id = 'testapp'
    instance.app.docker_main_service = 'main'
    instance.app.get_compose_dir.return_value = str(compose_dir)
    instance.app.get_compose_file.side_effect = lambda name: str(compose_dir / name)
    instance.app.get_cache_file.return_value = str(cache_file)
    instance.env_file_created = None
    with patch.object(MultiDocker, '_app_volumes', return_value=[]), \
            patch.object(MultiDocker, '_get_app_network', return_value=None), \
            patch(f'{MODULE}.ucr_run_filter', side_effect=lambda template, env: template), \
            patch(f'{MODULE}.app_ports', return_value=[('testapp', container, host) for container, host in ports]):
        instance._setup_yml(recreate=True)
    return (compose_dir / 'docker-compose.yml').read_text()


def test_setup_yml_keeps_host_ip_on_override(tmp_path):
    template = textwrap.dedent('''\
        services:
          main:
            image: example
            ports:
              - 127.0.0.1:8180:8180
              - '[::1]:9000:9000/udp'
        ''')
    content = _setup_yml(tmp_path, template, ports=[(8180, 40001)])
    assert content == textwrap.dedent('''\
        services:
          main:
            image: example
            ports:
            - 127.0.0.1:40001:8180
            - '[::1]:9000:9000/udp'
            volumes: []
            environment: {}
        ''')


def test_setup_yml_long_syntax(tmp_path):
    template = textwrap.dedent('''\
        services:
          main:
            image: example
            ports:
              - target: 8180
                published: "8180"
                host_ip: 127.0.0.1
                protocol: tcp
                mode: host
        ''')
    content = _setup_yml(tmp_path, template, ports=[(8180, 40001)])
    assert content == textwrap.dedent('''\
        services:
          main:
            image: example
            ports:
            - target: 8180
              published: 40001
              host_ip: 127.0.0.1
              protocol: tcp
              mode: host
            volumes: []
            environment: {}
        ''')


def test_setup_yml_without_host_ip(tmp_path):
    template = textwrap.dedent('''\
        services:
          main:
            image: example
            ports:
              - 8180:8180
              - 7600
              - 53/udp
          other:
            image: example
            ports:
              - "9000:9001"
        ''')
    content = _setup_yml(tmp_path, template, ports=[(8180, 40001), (443, 40002)])
    assert content == textwrap.dedent('''\
        services:
          main:
            image: example
            ports:
            - 40001:8180
            - 7600:7600
            - 53:53/udp
            - 40002:443
            volumes: []
            environment: {}
          other:
            image: example
            ports:
            - 9000:9001
        ''')


@pytest.mark.parametrize('ports,duplicate', [
    (['127.0.0.1:8180:8180', '[::1]:8180:8180'], '[::1]:8180:8180'),
    (['53', '40053:53/tcp'], '40053:53/tcp'),
])
def test_setup_yml_duplicate_container_port(tmp_path, ports, duplicate):
    # JSON is valid YAML
    template = json.dumps({'services': {'main': {'image': 'example', 'ports': ports}}})
    with pytest.raises(ValueError, match=re.escape(duplicate)):
        _setup_yml(tmp_path, template)
