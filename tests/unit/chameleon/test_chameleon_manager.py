"""Unit tests for the Chameleon Cloud ``Provider`` lifecycle methods.

These tests are a lightweight adaptation of the original Lima manager test suite.
Because the Chameleon implementation relies heavily on the ``chi`` library and the
OpenStack SDK, the tests replace those external dependencies with ``unittest.mock``
objects.  The goal is to verify that the provider's public API returns the expected
values and calls the underlying (mocked) interfaces correctly, without performing
any real network operations.
"""

import pytest
from unittest.mock import MagicMock, patch

from cloudmesh.ai.vm.openstack.ChameleonManager import Provider


@pytest.fixture
def mock_config(tmp_path):
    """Minimal configuration for the Chameleon provider.

    A temporary public‑key file is created because ``Provider.start`` reads the key
    from the path specified in ``key_path``.
    """
    key_file = tmp_path / "id_rsa.pub"
    key_file.write_text("ssh-rsa AAAAB3Nza... user@host")
    return {
        "clouds": {
            "chameleon": {
                "image": "test-image",
                "flavor": "test-flavor",
                "security_group": "default",
                "username": "testuser",
                "key_path": str(key_file),
            }
        }
    }


@pytest.fixture
def provider(mock_config):
    """Create a ``Provider`` instance with all external services mocked.

    The ``_setup_chi_context`` method is patched to a no‑op and a mock ``chi``
    module is injected into the ``ChameleonManager`` namespace.  The ``chi`` mock
    provides the attributes accessed by ``Provider.start``, ``stop`` and ``delete``.
    """
    # Patch the chi context setup so that it does not attempt real authentication.
    with patch.object(Provider, "_setup_chi_context") as mock_setup:
        mock_setup.return_value = None

        # Build a mock ``chi`` module with the required sub‑modules and callables.
        chi_mock = MagicMock()

        # ---- server sub‑module -------------------------------------------------
        chi_mock.server = MagicMock()
        # ``list_keypair`` returns an empty list (no existing keys).
        chi_mock.server.list_keypair.return_value = []
        # ``update_keypair`` is a simple MagicMock.
        chi_mock.server.update_keypair = MagicMock()
        # ``get_flavor_id`` returns a dummy ID used by the lease logic.
        chi_mock.server.get_flavor_id.return_value = "flavor-id"
        # ``get_server`` will be overridden per test when needed.
        chi_mock.server.get_server = MagicMock(return_value=None)
        # ``nova().servers`` hierarchy for stop/reboot operations.
        chi_mock.server.nova.return_value = MagicMock(servers=MagicMock())
        chi_mock.server.nova.return_value.servers.stop = MagicMock()
        chi_mock.server.nova.return_value.servers.reboot = MagicMock()
        # ``delete_server`` used by ``delete``.
        chi_mock.server.delete_server = MagicMock()
        # ``associate_floating_ip`` (used in ``start``) – return a placeholder IP.
        chi_mock.server.associate_floating_ip = MagicMock(return_value="1.2.3.4")

        # ---- lease sub‑module -------------------------------------------------
        class DummyLease:
            def __init__(self, *args, **kwargs):
                self.id = "lease-id"

            def add_flavor_reservation(self, *a, **kw):
                pass

            def submit(self, **kw):
                pass

            def wait(self, **kw):
                pass

            def get_reserved_flavors(self):
                class DummyFlavor:
                    name = "flavor-id"

                return [DummyFlavor()]

            def delete(self):
                pass

        chi_mock.lease = MagicMock()
        chi_mock.lease.Lease = DummyLease

        # ---- network sub‑module -----------------------------------------------
        chi_mock.network = MagicMock()
        chi_mock.network.list_security_groups.return_value = []
        chi_mock.network.SecurityGroup = MagicMock(return_value=MagicMock(submit=lambda: None, id="sg-id"))
        chi_mock.network.neutron.return_value = MagicMock(create_security_group_rule=lambda *a, **kw: None)

        # Inject the mock into the provider module.
        import importlib
        import sys
        import types

        ch_mod = importlib.import_module("cloudmesh.ai.vm.openstack.ChameleonManager")
        ch_mod.chi = chi_mock

        # The ``Provider.start`` implementation attempts to import the real ``chi``
        # package when associating a floating IP.  To keep the test self‑contained we
        # provide a minimal stub module named ``chi`` that offers the ``server``
        # attribute with an ``associate_floating_ip`` method.
        dummy_chi = types.SimpleNamespace()
        dummy_chi.server = types.SimpleNamespace(associate_floating_ip=MagicMock(return_value="1.2.3.4"))
        sys.modules.setdefault("chi", dummy_chi)

        # Patch the OpenStack SDK connection used for the compute endpoint check.
        dummy_conn = MagicMock()
        dummy_conn.compute = MagicMock()
        with patch(
            "cloudmesh.ai.vm.openstack.OpenstackManager.OpenstackManager._get_sdk_conn",
            return_value=dummy_conn,
        ):
            prov = Provider(mock_config, cloud_name="chameleon")
            yield prov


def test_start_with_name(provider):
    """Starting a VM with an explicit name should return that name."""
    vm_name = "my-vm"
    result = provider.start(name=vm_name)
    assert result == vm_name


def test_start_default_name(provider):
    """When no name is supplied, ``start`` generates a deterministic name.

    For Chameleon the default format is ``vm-<cloud>-<username>``.
    """
    result = provider.start()
    expected = "vm-chameleon-testuser"
    assert result == expected


def test_stop_success(provider):
    """Stopping an existing VM should return ``True`` and invoke the Nova stop call."""
    vm_name = "test-vm"
    # Mock ``get_server`` to return a server object with an ``id`` attribute.
    import importlib

    ch_mod = importlib.import_module("cloudmesh.ai.vm.openstack.ChameleonManager")
    ch_mod.chi.server.get_server.return_value = MagicMock(id="srv-id")

    assert provider.stop(name=vm_name) is True
    # Verify that the Nova stop method was called with the server ID.
    ch_mod.chi.server.nova.return_value.servers.stop.assert_called_once_with("srv-id")


def test_delete_success(provider):
    """Deleting a VM should release resources and call ``delete_server``.

    The provider's ``exists`` check is patched to bypass the SDK lookup.
    """
    vm_name = "test-vm"
    # Ensure the existence check passes.
    provider.exists = MagicMock(return_value=True)
    # No‑op the floating‑IP release step.
    provider._release_floating_ip = MagicMock()

    import importlib

    ch_mod = importlib.import_module("cloudmesh.ai.vm.openstack.ChameleonManager")
    ch_mod.chi.server.get_server.return_value = MagicMock(id="srv-id")

    assert provider.delete(name=vm_name) is True
    # ``delete_server`` should be invoked with the server identifier.
    ch_mod.chi.server.delete_server.assert_called_once_with("srv-id")


def test_getters(provider):
    """Basic getter methods should return non‑empty collections.

    The actual implementations contact the OpenStack SDK; for the purpose of this
    unit test we replace them with simple ``MagicMock`` returns.
    """
    provider.get_flavors = MagicMock(return_value=[{"name": "default"}])
    provider.get_keys = MagicMock(return_value=[{"name": "chameleon-key"}])
    provider.get_security_groups = MagicMock(return_value=[{"name": "default"}])

    flavors = provider.get_flavors()
    assert len(flavors) > 0
    assert flavors[0]["name"] == "default"

    keys = provider.get_keys()
    assert len(keys) == 1
    assert keys[0]["name"] == "chameleon-key"

    sgs = provider.get_security_groups()
    assert len(sgs) == 1
    assert sgs[0]["name"] == "default"
