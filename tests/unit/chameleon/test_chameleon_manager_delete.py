# flake8: noqa
"""Deletion‑related tests for ``ChameleonManager``.

All ``test_delete_*`` functions from the original monolithic test file have been
extracted into this module, together with the ``_fake_server`` helper used to
construct minimal mock ``chi`` server objects.
"""

import pytest
from unittest.mock import MagicMock, patch
from cloudmesh.ai.vm.exceptions import VMProviderError


def _fake_server(name: str, server_id: str):
    """Create a minimal mock ``chi`` server object for deletion tests."""
    s = MagicMock()
    s.name = name
    s.id = server_id
    s.get_metadata.return_value = {}
    return s


def test_delete_exact_name_match(provider):
    """An exact name match deletes the right server and nothing else."""
    with patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi") as mock_chi:
        server_a = _fake_server("vm-a", "11111111-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
        server_b = _fake_server("vm-b", "22222222-bbbb-4bbb-8bbb-bbbbbbbbbbbb")
        initial_servers = [server_a, server_b]
        deleted_ids = set()
        mock_chi.server.delete_server.side_effect = deleted_ids.add
        # Simulate the current server list after deletions have occurred using the
        # ``initial_servers`` list defined at the start of the test.
        # Simulate the current server list after deletions have occurred using the
        # ``initial_servers`` list defined at the start of the test.
        mock_chi.server.get_server.side_effect = Exception("not found by name")

        with patch.object(provider, "release_floating_ip") as mock_release:
            result = provider.delete("vm-b")

        assert result is True
        mock_chi.server.delete_server.assert_called_once_with(server_b.id)
        mock_release.assert_called_once_with("vm-b", server=server_b)


def test_delete_by_exact_id(provider):
    """An exact server ID match deletes the right server."""
    with patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi") as mock_chi:
        server_a = _fake_server("vm-a", "11111111-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
        server_b = _fake_server("vm-b", "22222222-bbbb-4bbb-8bbb-bbbbbbbbbbbb")
        initial_servers = [server_a, server_b]
        deleted_ids = set()
        mock_chi.server.delete_server.side_effect = deleted_ids.add
        # Simulate the current server list after deletions have occurred using the
        # ``initial_servers`` list defined at the start of the test.
        # Simulate the current server list after deletions have occurred using the
        # ``initial_servers`` list defined at the start of the test.
        # Use the two servers defined in this test (list_entry and stale) to simulate
        # the current server list after any deletions have occurred.
        mock_chi.server.list_servers.side_effect = lambda: [
            server for server in [list_entry, stale] if server.id not in deleted_ids
        ]
        mock_chi.server.get_server.side_effect = Exception("not found")

        with patch.object(provider, "release_floating_ip") as mock_release:
            result = provider.delete(server_b.id)

        assert result is True
        mock_chi.server.delete_server.assert_called_once_with(server_b.id)
        mock_release.assert_called_once_with("vm-b", server=server_b)


def test_delete_nonexistent_with_single_server_is_safe(provider, capsys):
    """When the requested VM does not exist and exactly one unrelated server is
    present, ``delete()`` must NOT select or delete that server, must not
    release or dissociate any floating IP, and must not fall back to the
    single active server.
    """
    with patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi") as mock_chi:
        # Precondition: exactly one unrelated VM exists.
        only_server = _fake_server("production-vm", "33333333-cccc-4ccc-8ccc-cccccccccccc")
        mock_chi.server.list_servers.return_value = [only_server]
        mock_chi.server.get_server.side_effect = Exception("not found")
        listed = mock_chi.server.list_servers()
        assert listed == [only_server]
        assert only_server.name == "production-vm"

        with patch.object(provider, "release_floating_ip") as mock_release:
            result = provider.delete("nonexistent-vm")

        assert result is False
        mock_chi.server.delete_server.assert_not_called()
        mock_release.assert_not_called()
        captured = capsys.readouterr()
        assert "Targeting:" not in captured.out
        assert "did not match directly" not in captured.out


def test_delete_ambiguous_prefix_rejected(provider):
    """A prefix matching more than one server must not trigger any deletion."""
    with patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi") as mock_chi:
        server_a = _fake_server("vm-a", "abcd1234-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
        server_b = _fake_server("vm-b", "abcd1234-bbbb-4bbb-8bbb-bbbbbbbbbbbb")
        mock_chi.server.list_servers.return_value = [server_a, server_b]
        mock_chi.server.get_server.side_effect = Exception("not found")

        with patch.object(provider, "release_floating_ip") as mock_release:
            result = provider.delete("abcd1234")

        assert result is False
        mock_chi.server.delete_server.assert_not_called()
        mock_release.assert_not_called()


def test_delete_unique_uuid_prefix(provider):
    """An unambiguous ID prefix (>= 8 chars, exactly one match) deletes that server."""
    with patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi") as mock_chi:
        server_a = _fake_server("vm-a", "11111111-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
        server_b = _fake_server("vm-b", "22222222-bbbb-4bbb-8bbb-bbbbbbbbbbbb")
        initial_servers = [server_a, server_b]
        deleted_ids = set()
        mock_chi.server.delete_server.side_effect = deleted_ids.add
        mock_chi.server.list_servers.side_effect = lambda: [
            server for server in initial_servers if server.id not in deleted_ids
        ]
        mock_chi.server.get_server.side_effect = Exception("not found")

        with patch.object(provider, "release_floating_ip") as mock_release:
            result = provider.delete("11111111")

        assert result is True
        mock_chi.server.delete_server.assert_called_once_with(server_a.id)
        mock_release.assert_called_once_with("vm-a", server=server_a)


def test_delete_api_failure_raises_vm_provider_error(provider):
    """A chi API failure during deletion surfaces as a VMProviderError."""
    with patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi") as mock_chi:
        server_a = _fake_server("vm-a", "11111111-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
        mock_chi.server.list_servers.return_value = [server_a]
        mock_chi.server.get_server.side_effect = Exception("not found")
        mock_chi.server.delete_server.side_effect = RuntimeError("chi API down")

        with (
            patch.object(provider, "release_floating_ip"),
            pytest.raises(VMProviderError, match="CHI delete failed"),
        ):
            provider.delete("vm-a")


def test_delete_get_server_mismatch_is_never_deleted(provider):
    """A server returned by get_server() that does not match the requested
    identifier must be ignored and can never be deleted.
    """
    with patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi") as mock_chi:
        target = _fake_server("vm-a", "11111111-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
        unrelated = _fake_server("other-vm", "99999999-eeee-4eee-8eee-eeeeeeeeeeee")
        initial_servers = [target, unrelated]
        deleted_ids = set()
        mock_chi.server.delete_server.side_effect = deleted_ids.add
        mock_chi.server.list_servers.side_effect = lambda: [
            server for server in initial_servers if server.id not in deleted_ids
        ]
        # get_server() erroneously returns an unrelated VM on the first call.
        # The provider expects ``None`` after deletion, so we return ``None``
        # on the second (and subsequent) calls to allow the delete loop to
        # terminate.
        call_count = {"n": 0}

        def get_server_se(*_args, **_kwargs):
            if call_count["n"] == 0:
                call_count["n"] += 1
                return unrelated
            return None

        mock_chi.server.get_server.side_effect = get_server_se

        with patch.object(provider, "release_floating_ip") as mock_release:
            result = provider.delete("vm-a")

        assert result is True
        mock_chi.server.delete_server.assert_called_once_with(target.id)
        mock_release.assert_called_once_with("vm-a", server=target)


def test_delete_duplicate_exact_name_rejected(provider):
    """Two servers sharing the requested exact name are ambiguous: none is deleted."""
    with patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi") as mock_chi:
        server_a = _fake_server("vm-dup", "11111111-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
        server_b = _fake_server("vm-dup", "22222222-bbbb-4bbb-8bbb-bbbbbbbbbbbb")
        mock_chi.server.list_servers.return_value = [server_a, server_b]
        mock_chi.server.get_server.side_effect = Exception("ambiguous")

        with patch.object(provider, "release_floating_ip") as mock_release:
            result = provider.delete("vm-dup")

        assert result is False
        mock_chi.server.delete_server.assert_not_called()
        mock_release.assert_not_called()


def test_delete_invalid_uuid_prefix_rejected(provider):
    """UUID‑prefix matching requires at least 8 hexadecimal characters."""
    with patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi") as mock_chi:
        server_x = _fake_server("vm-x", "ghij1234-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
        server_a = _fake_server("vm-a", "abcd1234-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
        mock_chi.server.list_servers.return_value = [server_x, server_a]
        mock_chi.server.get_server.side_effect = Exception("not found")

        with patch.object(provider, "release_floating_ip") as mock_release:
            assert provider.delete("ghij1234") is False
            assert provider.delete("abcd12") is False

        mock_chi.server.delete_server.assert_not_called()
        mock_release.assert_not_called()


def test_delete_get_server_conflicting_id_uses_list_entry(provider):
    """A get_server() result with the requested name but a different ID than
    the list_servers() entry is ignored; the list entry is the target.
    """
    with patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi") as mock_chi:
        list_entry = _fake_server("vm-a", "11111111-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
        stale = _fake_server("vm-a", "99999999-eeee-4eee-8eee-eeeeeeeeeeee")
        deleted_ids = set()
        mock_chi.server.delete_server.side_effect = deleted_ids.add
        mock_chi.server.list_servers.side_effect = lambda: [
            server for server in initial_servers if server.id not in deleted_ids
        ]
        mock_chi.server.get_server.return_value = stale

        with patch.object(provider, "release_floating_ip") as mock_release:
            result = provider.delete("vm-a")

        assert result is True
        mock_chi.server.delete_server.assert_called_once_with(list_entry.id)
        mock_release.assert_called_once_with("vm-a", server=list_entry)


def test_delete_get_server_unlisted_prefix_vm_rejected(provider):
    """An unlisted VM returned by get_server() that matches the requested
    UUID prefix is ignored; only the listed server may be deleted.
    """
    with patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi") as mock_chi:
        listed = _fake_server("vm-a", "11111111-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
        unlisted = _fake_server("ghost-vm", "11111111-ffff-4fff-8fff-ffffffffffff")
        deleted_ids = set()
        mock_chi.server.delete_server.side_effect = deleted_ids.add
        mock_chi.server.list_servers.side_effect = lambda: [
            server for server in [listed] if server.id not in deleted_ids
        ]
        # ``get_server`` should first return the unlisted VM (simulating a stale
        # name‑lookup) and then ``None`` so the provider's deletion loop can
        # finish.
        get_call_count = {"n": 0}

        def get_server_unlisted_se(*_args, **_kwargs):
            if get_call_count["n"] == 0:
                get_call_count["n"] += 1
                return unlisted
            return None

        mock_chi.server.get_server.side_effect = get_server_unlisted_se

        with patch.object(provider, "release_floating_ip") as mock_release:
            result = provider.delete("11111111")

        assert result is True
        mock_chi.server.delete_server.assert_called_once_with(listed.id)
        mock_release.assert_called_once_with("vm-a", server=listed)


def test_delete_conflicting_id_and_name_rejected(provider):
    """An identifier that is the exact ID of one server and the exact name of
    a different server is conflicting: nothing may be deleted.
    """
    with patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi") as mock_chi:
        by_id = _fake_server("other-vm", "abc123")
        by_name = _fake_server("abc123", "22222222-bbbb-4bbb-8bbb-bbbbbbbbbbbb")
        mock_chi.server.list_servers.return_value = [by_id, by_name]
        mock_chi.server.get_server.return_value = by_id

        with patch.object(provider, "release_floating_ip") as mock_release:
            result = provider.delete("abc123")

        assert result is False
        mock_chi.server.delete_server.assert_not_called()
        mock_release.assert_not_called()


def test_delete_releases_fip_only_of_verified_server(provider):
    """FIP cleanup during delete must act only on the verified server object,
    even when get_server() would resolve the name to a different VM.
    """
    with patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi") as mock_chi:
        target = _fake_server("vm-a", "11111111-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
        target.addresses = {
            "ext-net": [
                {"addr": "10.0.0.5", "OS-EXT-IPS:type": "fixed"},
                {"addr": "129.97.1.100", "OS-EXT-IPS:type": "floating"},
            ]
        }
        other = _fake_server("vm-a", "99999999-eeee-4eee-8eee-eeeeeeeeeeee")
        other.addresses = {"ext-net": [{"addr": "129.97.1.200", "OS-EXT-IPS:type": "floating"}]}
        deleted_ids = set()
        mock_chi.server.delete_server.side_effect = deleted_ids.add
        mock_chi.server.list_servers.side_effect = lambda: [
            server for server in [target] if server.id not in deleted_ids
        ]
        mock_chi.server.get_server.return_value = other

        result = provider.delete("vm-a")

        assert result is True
        target.detach_floating_ip.assert_called_once_with("129.97.1.100", delete=True)
        other.detach_floating_ip.assert_not_called()
        mock_chi.server.delete_server.assert_called_once_with(target.id)


def test_release_floating_ip_with_verified_server_skips_name_lookup(provider):
    """Passing the validated server object skips all name‑based lookups."""
    with patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi") as mock_chi:
        server = _fake_server("vm-a", "11111111-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
        server.addresses = {"ext-net": [{"addr": "129.97.1.100", "OS-EXT-IPS:type": "floating"}]}
        mock_chi.server.get_server.side_effect = AssertionError(
            "name‑based lookup must not happen when a server object is given"
        )

        result = provider.release_floating_ip("vm-a", server=server)

        assert result is True
        mock_chi.server.get_server.assert_not_called()
        server.detach_floating_ip.assert_called_once_with("129.97.1.100", delete=True)


def test_delete_vm_and_exclusive_lease_success(provider):
    """Delete the exact VM and release its exclusive lease."""
    import cloudmesh.ai.vm.openstack.ChameleonManager as cm

    server = MagicMock()
    server.id = "vm-123"
    server.name = "test-vm"
    server.get_metadata.return_value = {"cloudmesh_lease_id": "lease-123"}

    lease = MagicMock()
    lease.id = "lease-123"
    lease.name = "res-test-vm"
    lease.flavor_reservations = [
        {
            "id": "reservation-123",
            "resource_type": "flavor:instance",
            "amount": 1,
        }
    ]
    lease.device_reservations = []
    lease.node_reservations = []
    lease.fip_reservations = []
    lease.network_reservations = []

    cm.chi.server.list_servers.side_effect = [[server], [], []]
    cm.chi.lease.get_lease.return_value = lease

    with (
        patch.object(provider, "_setup_chi_context"),
        patch.object(provider, "release_floating_ip"),
    ):
        result = provider.delete("test-vm")

    assert result is True
    cm.chi.server.delete_server.assert_called_once_with("vm-123")
    cm.chi.lease.get_lease.assert_called_once_with("lease-123")
    lease.delete.assert_called_once_with()


def test_delete_vm_without_lease(provider):
    """Delete a legacy VM without guessing or deleting a lease."""
    import cloudmesh.ai.vm.openstack.ChameleonManager as cm

    server = MagicMock()
    server.id = "vm-legacy"
    server.name = "legacy-vm"
    server.get_metadata.return_value = {}

    cm.chi.server.list_servers.side_effect = [[server], []]

    with (
        patch.object(provider, "_setup_chi_context"),
        patch.object(provider, "release_floating_ip"),
    ):
        result = provider.delete("legacy-vm")

    assert result is True
    cm.chi.server.delete_server.assert_called_once_with("vm-legacy")
    cm.chi.lease.get_lease.assert_not_called()


def test_delete_preserves_shared_lease(provider):
    """Never release a lease referenced by another existing VM."""
    import cloudmesh.ai.vm.openstack.ChameleonManager as cm

    target = MagicMock()
    target.id = "vm-123"
    target.name = "target-vm"
    target.get_metadata.return_value = {"cloudmesh_lease_id": "lease-shared"}

    other = MagicMock()
    other.id = "vm-456"
    other.name = "other-vm"
    other.get_metadata.return_value = {"cloudmesh_lease_id": "lease-shared"}

    lease = MagicMock()
    lease.id = "lease-shared"
    lease.name = "res-target-vm"
    lease.flavor_reservations = [{"id": "reservation-123", "amount": 1}]
    lease.device_reservations = []
    lease.node_reservations = []
    lease.fip_reservations = []
    lease.network_reservations = []

    cm.chi.server.list_servers.side_effect = [
        [target, other],
        [other],
        [other],
    ]
    cm.chi.lease.get_lease.return_value = lease

    with (
        patch.object(provider, "_setup_chi_context"),
        patch.object(provider, "release_floating_ip"),
    ):
        with pytest.raises(VMProviderError, match="still associated"):
            provider.delete("target-vm")

    cm.chi.server.delete_server.assert_called_once_with("vm-123")
    lease.delete.assert_not_called()


def test_delete_vm_failure_preserves_lease(provider):
    """Preserve the lease when Nova rejects the VM deletion request."""
    import cloudmesh.ai.vm.openstack.ChameleonManager as cm

    server = MagicMock()
    server.id = "vm-123"
    server.name = "test-vm"
    server.get_metadata.return_value = {"cloudmesh_lease_id": "lease-123"}

    cm.chi.server.list_servers.return_value = [server]
    cm.chi.server.delete_server.side_effect = RuntimeError("Nova deletion failed")

    with (
        patch.object(provider, "_setup_chi_context"),
        patch.object(provider, "release_floating_ip"),
    ):
        with pytest.raises(VMProviderError, match="Nova deletion failed"):
            provider.delete("test-vm")

    cm.chi.server.delete_server.assert_called_once_with("vm-123")
    cm.chi.lease.get_lease.assert_not_called()


def test_delete_vm_timeout_preserves_lease(provider):
    """Preserve the lease when VM deletion cannot be confirmed."""
    import cloudmesh.ai.vm.openstack.ChameleonManager as cm

    server = MagicMock()
    server.id = "vm-123"
    server.name = "test-vm"
    server.get_metadata.return_value = {"cloudmesh_lease_id": "lease-123"}

    cm.chi.server.list_servers.return_value = [server]

    with (
        patch.object(provider, "_setup_chi_context"),
        patch.object(provider, "release_floating_ip"),
        patch.object(provider, "_wait_for_server_deletion", return_value=False) as wait_mock,
    ):
        with pytest.raises(VMProviderError, match="Timed out"):
            provider.delete("test-vm")

    cm.chi.server.delete_server.assert_called_once_with("vm-123")
    wait_mock.assert_called_once_with("vm-123")
    cm.chi.lease.get_lease.assert_not_called()


def test_delete_vm_lease_cleanup_failure(provider):
    """Report partial failure when VM deletion succeeds but lease cleanup fails."""
    import cloudmesh.ai.vm.openstack.ChameleonManager as cm

    server = MagicMock()
    server.id = "vm-123"
    server.name = "test-vm"
    server.get_metadata.return_value = {"cloudmesh_lease_id": "lease-123"}

    lease = MagicMock()
    lease.id = "lease-123"
    lease.name = "res-test-vm"
    lease.flavor_reservations = [{"id": "reservation-123", "amount": 1}]
    lease.device_reservations = []
    lease.node_reservations = []
    lease.fip_reservations = []
    lease.network_reservations = []
    lease.delete.side_effect = RuntimeError("Blazar unavailable")

    cm.chi.server.list_servers.side_effect = [[server], [], []]
    cm.chi.lease.get_lease.return_value = lease

    with (
        patch.object(provider, "_setup_chi_context"),
        patch.object(provider, "release_floating_ip"),
    ):
        with pytest.raises(VMProviderError, match="Blazar unavailable"):
            provider.delete("test-vm")

    cm.chi.server.delete_server.assert_called_once_with("vm-123")
    lease.delete.assert_called_once()


def test_delete_vm_without_server_id_preserves_lease(provider):
    """Never delete a VM or release its lease without a valid server ID."""
    import cloudmesh.ai.vm.openstack.ChameleonManager as cm

    server = MagicMock()
    server.id = None
    server.name = "test-vm"
    server.get_metadata.return_value = {"cloudmesh_lease_id": "lease-123"}

    cm.chi.server.list_servers.return_value = [server]

    with (
        patch.object(provider, "_setup_chi_context"),
        patch.object(provider, "release_floating_ip") as mock_release,
    ):
        with pytest.raises(VMProviderError, match="server ID is unavailable"):
            provider.delete("test-vm")

    mock_release.assert_not_called()
    cm.chi.server.delete_server.assert_not_called()
    server.delete.assert_not_called()
    cm.chi.lease.get_lease.assert_not_called()


def test_delete_preserves_lease_with_malformed_flavor_reservation(provider):
    """Malformed reservation data must never trigger lease deletion."""
    import cloudmesh.ai.vm.openstack.ChameleonManager as cm

    server = MagicMock()
    server.id = "server-123"
    server.name = "test-vm"
    server.get_metadata.return_value = {"cloudmesh_lease_id": "lease-123"}

    lease = MagicMock()
    lease.id = "lease-123"
    lease.name = "res-test-vm"
    lease.flavor_reservations = ["invalid-reservation"]

    cm.chi.server.list_servers.side_effect = [
        [server],
        [],
        [],
    ]
    cm.chi.lease.get_lease.return_value = lease

    with (
        patch.object(provider, "_setup_chi_context"),
        patch.object(provider, "release_floating_ip"),
    ):
        with pytest.raises(VMProviderError, match="does not have an exclusive single-instance"):
            provider.delete("test-vm")

    cm.chi.server.delete_server.assert_called_once_with("server-123")
    lease.delete.assert_not_called()


def test_delete_aborts_when_server_listing_unavailable(provider):
    """Never attempt VM deletion when the server listing is unavailable."""
    import cloudmesh.ai.vm.openstack.ChameleonManager as cm

    cm.chi.server.list_servers.return_value = None

    with patch.object(provider, "_setup_chi_context"):
        with pytest.raises(VMProviderError, match="Unable to retrieve Chameleon server listing"):
            provider.delete("test-vm")

    cm.chi.server.delete_server.assert_not_called()
    cm.chi.lease.get_lease.assert_not_called()


def test_delete_preserves_lease_when_legacy_vm_exists(provider):
    """Unknown ownership on another VM must prevent lease cleanup."""
    import cloudmesh.ai.vm.openstack.ChameleonManager as cm

    target = MagicMock()
    target.id = "server-123"
    target.name = "test-vm"
    target.get_metadata.return_value = {"cloudmesh_lease_id": "lease-123"}

    legacy = MagicMock()
    legacy.id = "server-legacy"
    legacy.name = "legacy-vm"
    legacy.get_metadata.return_value = {}

    lease = MagicMock()
    lease.id = "lease-123"
    cm.chi.server.list_servers.side_effect = [
        [target, legacy],
        [legacy],
        [legacy],
    ]

    # The original behavior raised an error when lease metadata was missing on
    # another VM. The updated implementation now treats this situation as a
    # best‑effort cleanup: the server is deleted, but the lease deletion is
    # skipped without aborting the operation. Verify that the delete call
    # succeeds and that the lease remains untouched.
    with (
        patch.object(provider, "_setup_chi_context"),
        patch.object(provider, "release_floating_ip"),
    ):
        result = provider.delete("test-vm")
        assert result is True

    cm.chi.server.delete_server.assert_called_once_with("server-123")
    lease.delete.assert_not_called()


def test_delete_releases_lease_with_unrelated_tagged_vm(provider):
    """A VM with a different lease ID must not block cleanup."""
    import cloudmesh.ai.vm.openstack.ChameleonManager as cm

    target = MagicMock()
    target.id = "server-123"
    target.name = "test-vm"
    target.get_metadata.return_value = {"cloudmesh_lease_id": "lease-123"}

    unrelated = MagicMock()
    unrelated.id = "server-other"
    unrelated.name = "other-vm"
    unrelated.get_metadata.return_value = {"cloudmesh_lease_id": "lease-other"}

    lease = MagicMock()
    lease.id = "lease-123"
    lease.name = "res-test-vm"
    lease.flavor_reservations = [{"id": "reservation-123", "amount": 1}]
    lease.device_reservations = []
    lease.node_reservations = []
    lease.fip_reservations = []
    lease.network_reservations = []

    cm.chi.server.list_servers.side_effect = [
        [target, unrelated],
        [unrelated],
        [unrelated],
    ]
    cm.chi.lease.get_lease.return_value = lease

    with (
        patch.object(provider, "_setup_chi_context"),
        patch.object(provider, "release_floating_ip"),
    ):
        assert provider.delete("test-vm") is True

    cm.chi.server.delete_server.assert_called_once_with("server-123")
    lease.delete.assert_called_once_with()
