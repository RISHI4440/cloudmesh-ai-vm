"""Phase C – SSH key management on a running VM.

These tests cover uploading a public key, verifying its presence via the
configured connectivity strategy, deleting the key and confirming its removal.
All operations are performed on the VM created by the ``running_vm`` fixture.
"""

from ..lifecycle_unified import verify_key_presence


def test_upload_key(provider_obj, running_vm):
    vm_name, pub_key, _ = running_vm
    assert provider_obj.upload_key(pub_key, "smoke-key", vm_name) is True


def test_key_presence(provider_obj, provider_cfg, running_vm, ssh_key):
    vm_name, pub_key, priv_key = running_vm
    # ``verify_key_presence`` checks for the comment inserted by ``upload_key``.
    assert (
        verify_key_presence(
            provider_obj,
            vm_name,
            pub_key,
            priv_key,
            provider_cfg.connectivity_strategy,
            key_name="smoke-key",
        )
        is True
    )


def test_delete_key(provider_obj, running_vm):
    vm_name, _, _ = running_vm
    assert provider_obj.delete_key("smoke-key", vm_name) is True


def test_key_absence(provider_obj, provider_cfg, running_vm, ssh_key):
    vm_name, pub_key, priv_key = running_vm
    # After deletion the comment (and thus the key line) should no longer be present.
    assert not verify_key_presence(
        provider_obj,
        vm_name,
        pub_key,
        priv_key,
        provider_cfg.connectivity_strategy,
        key_name="smoke-key",
    )
