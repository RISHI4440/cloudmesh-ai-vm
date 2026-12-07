# flake8: noqa
"""Common fixtures for Chameleon manager unit tests.

This module provides three fixtures used across the split test files:

* ``mock_config`` – a minimal configuration dictionary for a Chameleon cloud.
* ``provider`` – a ``Provider`` instance with all external calls mocked out.
* ``lease_start_setup`` – additional setup for tests that exercise ``Provider.start``.

Keeping these fixtures in a ``conftest.py`` file reduces duplication and
ensures that all tests operate on the same mock environment.
"""

import sys
import types
import pytest
from unittest.mock import MagicMock, patch, mock_open, PropertyMock
from keystoneauth1.exceptions.catalog import EndpointNotFound
from cloudmesh.ai.vm.openstack.ChameleonManager import Provider


@pytest.fixture
def mock_config():
    """Return a minimal cloud configuration for the Chameleon provider."""
    return {
        "clouds": {
            "chameleon": {
                "site": "kvm@tacc",
                "project_name": "test-project",
                "auth_url": "https://api.tacc.chameleoncloud.org/v3",
                "username": "test-user",
                "password": "test-password",  # pragma: allowlist secret
                "domain_name": "Default",
            }
        }
    }


@pytest.fixture
def provider(mock_config):
    """Create a ``Provider`` instance with all external dependencies mocked.

    The real ``ChameleonManager`` imports a number of objects from the ``chi``
    SDK.  In the test environment we replace ``chi`` and the authentication shim
    with ``MagicMock`` objects and also provide a dummy ``openstack`` module that
    raises ``EndpointNotFound`` for the compute service – this matches the
    behaviour required by the original test suite.
    """
    # Patch the top‑level ``chi`` reference and the authentication shim.
    patchers = [
        patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi"),
        patch("cloudmesh.ai.vm.openstack.ChameleonManager.authenticate_chi_from_cloud"),
    ]

    mocks = [p.start() for p in patchers]
    mock_chi = mocks[0]

    # Basic configuration look‑ups performed by the provider.
    mock_chi.get.side_effect = lambda key: {
        "site": "kvm@tacc",
        "project_name": "test-project",
        "project_id": "proj-123",
        "user_id": "user-456",
        "allocation": "1000 SU",
    }.get(key)

    # -----------------------------------------------------------------
    # Prepare a dummy ``openstack`` module to avoid importing the real SDK.
    # The dummy module provides a ``connect`` function that returns a MagicMock
    # with a ``compute`` property that raises ``EndpointNotFound`` when accessed.
    # -----------------------------------------------------------------
    dummy_openstack = types.ModuleType("openstack")
    mock_conn = MagicMock()
    type(mock_conn).compute = PropertyMock(
        side_effect=EndpointNotFound("publicURL endpoint for compute service in KVM@TACC region not found")
    )
    mock_conn.session = MagicMock()
    mock_conn.session.auth = MagicMock()
    mock_conn.network = MagicMock()
    mock_conn.network.ports.return_value = []
    mock_conn.network.floating_ips.return_value = []
    dummy_openstack.connect = MagicMock(return_value=mock_conn)
    sys.modules["openstack"] = dummy_openstack

    # Minimal ``chi.server`` attributes required by ``Provider.start``.
    mock_chi.server = MagicMock()
    mock_chi.server.list_keypair.return_value = []
    mock_chi.server.update_keypair.return_value = True
    mock_chi.server.get_server.return_value = None

    try:
        p = Provider(mock_config, cloud_name="chameleon")
        yield p
    finally:
        # Clean up the dummy ``openstack`` module to avoid side‑effects.
        sys.modules.pop("openstack", None)
        for p in reversed(patchers):
            p.stop()


@pytest.fixture
def lease_start_setup(provider, monkeypatch):
    """Prepare ``Provider.start`` for isolated lease tests.

    The test suite exercises many rollback and failure paths that involve the
    ``OpenstackManager`` SDK.  This fixture replaces the SDK connection with a
    ``MagicMock`` and ensures that the ``chi`` mock behaves as expected for the
    lease‑related tests.
    """
    import cloudmesh.ai.vm.openstack.ChameleonManager as cm
    from cloudmesh.ai.vm.openstack.OpenstackManager import OpenstackManager

    # Ensure the environment variable that forces the mock cloud is not set.
    monkeypatch.delenv("CLOUDMESH_CHAMELEON_MOCK", raising=False)

    # Update the provider configuration with values required for ``start``.
    provider.config["clouds"]["chameleon"].update(
        {
            "key_path": "/tmp/test-chameleon-key.pub",
            "image": "test-image",
            "flavor": "test-flavor",
        }
    )

    # Mock the OpenStack SDK connection used by ``OpenstackManager``.
    connection = MagicMock()
    connection.compute = MagicMock()
    monkeypatch.setattr(
        OpenstackManager,
        "_get_sdk_conn",
        lambda self: connection,
    )

    # ``chi`` helpers used by ``Provider.start``.
    cm.chi.server.list_keypair.return_value = []
    cm.chi.server.get_server.return_value = None
    cm.chi.server.get_flavor_id.return_value = "flavor-123"

    # Patch the context‑setup method and provide a fake public key file.
    with (
        patch.object(provider, "_setup_chi_context"),
        patch("builtins.open", mock_open(read_data="ssh-rsa TESTKEY")),
    ):
        yield cm
