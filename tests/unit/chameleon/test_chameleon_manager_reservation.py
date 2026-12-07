# flake8: noqa
"""Reservation‑related tests for ``ChameleonManager``.

These tests cover lease creation, handling of missing project configuration,
and retrieval of account information.  They are grouped together because they
exercise the same logical area of the provider class.
"""

import pytest
from unittest.mock import MagicMock, patch, mock_open
from cloudmesh.ai.vm.exceptions import VMProviderError


def test_create_reservation_success(provider):
    """A successful call to ``create_reservation`` should return the lease ID."""
    with patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi") as mock_chi:
        mock_chi.lease.lease_duration.return_value = ("2026-10-06", "2026-10-07")
        mock_lease = MagicMock()
        mock_lease.id = "lease-123"
        mock_chi.lease.create_lease.return_value = mock_lease

        result = provider.create_reservation(
            name="smoke-reservation",
            node_type="bare_metal",
            count=1,
            duration=1,
        )

        assert result == "lease-123"


def test_create_reservation_no_project(provider):
    """When ``project_name`` is ``None`` the provider should return ``None``."""
    provider.config["clouds"]["chameleon"]["project_name"] = None

    result = provider.create_reservation(
        name="smoke-reservation",
        node_type="bare_metal",
        count=1,
    )

    assert result is None


def test_get_account_info_success(provider):
    """``get_account_info`` should return the values from the mocked config."""
    info = provider.get_account_info()

    assert info["site"] == "kvm@tacc"
    assert info["project_name"] == "test-project"
    assert info["project_id"] == "proj-123"
    assert info["user_id"] == "user-456"
    assert info["allocation"] == "1000 SU"


def test_start_compute_endpoint_missing(provider):
    """Ensure that a missing compute endpoint results in a clear ``VMProviderError``.

    The provider should attempt to validate the OpenStack SDK connection before
    performing any key‑pair operations.  When the compute service endpoint is not
    available, ``VMProviderError`` with a helpful hint must be raised.
    """
    # Provide a dummy public‑key path so that the code attempts to read the key.
    provider.config["clouds"]["chameleon"]["key_path"] = "/tmp/fake.pub"

    import cloudmesh.ai.vm.openstack.ChameleonManager as cm

    # The ``chi`` mock must return an empty key‑pair list to force the code path.
    cm.chi.server.list_keypair.return_value = []

    # Mock the file read for the public key.
    with patch(
        "builtins.open",
        mock_open(read_data="ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABAQCtest"),
    ):
        with pytest.raises(VMProviderError) as excinfo:
            provider.start(name="test-vm")

        # The error message should contain a concise hint about the missing compute
        # endpoint.
        assert "Compute service endpoint not found" in str(excinfo.value)
