"""Unit tests for the Chameleon Cloud ``Provider`` key management API.

These tests are adapted from the original Lima provider test suite.  The
implementation of ``Provider.upload_key`` and ``Provider.delete_key`` in the
``ChameleonManager`` differs from the Lima version – the Chameleon provider
does **not** require a ``vm_name`` argument and performs the actual upload via
the ``chi`` library rather than executing a ``limactl`` command.

The test suite therefore:

* imports :class:`cloudmesh.ai.vm.openstack.ChameleonManager.Provider`
* uses a temporary public‑key file populated with a string that contains a
  single quote to verify proper handling and escaping.
* patches the ``_setup_chi_context`` method to a no‑op and injects a mock ``chi``
  module that provides the subset of the ``chi`` API used by the provider.
* validates that ``upload_key`` returns ``True`` and that the mock ``update_keypair``
  method was called with the expected arguments.
* verifies that missing files or an omitted ``vm_name`` (which is ignored by the
  Chameleon implementation) result in ``False`` without invoking any external
  commands.
* checks that ``delete_key`` returns ``True`` and calls ``chi.server.nova().keypairs.delete``.

Only the behaviours specific to ``ChameleonManager`` are exercised – the heavy
``chi`` interactions are fully mocked so the tests run quickly and deterministically
without external network access.
"""

from pathlib import Path

from unittest.mock import MagicMock
from unittest.mock import patch

import pytest

from cloudmesh.ai.vm.openstack.ChameleonManager import Provider


@pytest.fixture
def mock_config(tmp_path):
    """Provide a minimal configuration for the Chameleon provider.

    The configuration includes a temporary SSH public‑key file path because the
    ``upload_key`` implementation reads the file from disk.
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
    """Create a ``Provider`` instance with the ``chi`` module mocked.

    The ``_setup_chi_context`` method is patched to a no‑op.  After creating the
    provider we assign a mock ``chi`` object to the module namespace so that the
    provider's ``upload_key`` and ``delete_key`` methods can call the expected
    functions without contacting a real Chameleon Cloud deployment.
    """
    # Patch the context setup to a dummy implementation.
    with patch.object(Provider, "_setup_chi_context") as mock_setup:
        mock_setup.return_value = None

        # Construct a simple ``chi`` mock with the required attributes.
        chi_mock = MagicMock()
        chi_mock.server = MagicMock()
        chi_mock.server.update_keypair = MagicMock()
        chi_mock.server.nova = MagicMock()
        chi_mock.server.nova.return_value.keypairs.delete = MagicMock()

        # Inject the mock into the module that defines ``Provider``.
        import importlib

        ch_mod = importlib.import_module("cloudmesh.ai.vm.openstack.ChameleonManager")
        ch_mod.chi = chi_mock

        # Instantiate the provider – the cloud name for Chameleon is ``"chameleon"``.
        prov = Provider(mock_config, cloud_name="chameleon")
        yield prov


def test_upload_key_escaping(provider, tmp_path):
    """``upload_key`` should read the key file and forward it to ``chi``.

    The public‑key content includes a single quote to ensure that any string
    handling performed by the provider does not break quoting.
    """
    key_content = "ssh-rsa AAAAB3Nza... 'quote' ... user@host"
    key_file: Path = tmp_path / "id_rsa.pub"
    key_file.write_text(key_content)

    key_name = "my'key'name"
    vm_name = "test-vm"

    # ``upload_key`` returns ``True`` on success.
    assert provider.upload_key(str(key_file), key_name, vm_name) is True

    # The mock ``update_keypair`` should have been called with the key name and the
    # raw key content (no additional quoting is performed by the provider).
    import importlib

    ch_mod = importlib.import_module("cloudmesh.ai.vm.openstack.ChameleonManager")
    ch_mod.chi.server.update_keypair.assert_called_once_with(key_name, key_content)


def test_delete_key_escaping(provider):
    """``delete_key`` should invoke the Nova ``keypairs.delete`` method."""
    key_name = "my/key'name"
    vm_name = "test-vm"

    assert provider.delete_key(key_name, vm_name) is True

    import importlib

    ch_mod = importlib.import_module("cloudmesh.ai.vm.openstack.ChameleonManager")
    # ``delete`` is called via ``chi.server.nova().keypairs.delete``.
    ch_mod.chi.server.nova.return_value.keypairs.delete.assert_called_once_with(key_name)


def test_upload_key_missing_file(provider, tmp_path):
    """Missing key files cause ``upload_key`` to return ``False`` without side‑effects."""
    missing_path = tmp_path / "nonexistent.pub"
    vm_name = "test-vm"
    assert provider.upload_key(str(missing_path), "key", vm_name) is False

    # The ``update_keypair`` mock should not have been invoked.
    import importlib

    ch_mod = importlib.import_module("cloudmesh.ai.vm.openstack.ChameleonManager")
    ch_mod.chi.server.update_keypair.assert_not_called()


def test_upload_key_missing_vm_name(provider, tmp_path):
    """The Chameleon ``upload_key`` implementation does **not** require a VM name.

    The original Lima test expected ``False`` when ``vm_name`` was omitted.  For
    Chameleon the argument is ignored, so the operation succeeds.
    """
    key_file = tmp_path / "id_rsa.pub"
    key_file.write_text("ssh-rsa AAAAB3Nza... user@host")

    assert provider.upload_key(str(key_file), "my-key") is True

    # Verify the keypair update was performed.
    import importlib

    ch_mod = importlib.import_module("cloudmesh.ai.vm.openstack.ChameleonManager")
    ch_mod.chi.server.update_keypair.assert_called()


def test_delete_key_missing_vm_name(provider):
    """Deleting a key does not depend on a VM name for Chameleon.

    The function should succeed and call the Nova ``keypairs.delete`` method even
    when ``vm_name`` is ``None``.
    """
    assert provider.delete_key("some-key") is True

    import importlib

    ch_mod = importlib.import_module("cloudmesh.ai.vm.openstack.ChameleonManager")
    ch_mod.chi.server.nova.return_value.keypairs.delete.assert_called_once_with("some-key")
