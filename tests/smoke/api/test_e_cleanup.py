"""Phase E – Stop and delete the VM, verifying that it is removed from the list."""


def test_stop_and_delete(provider_obj, provider_cfg, running_vm):
    vm_name, _, _ = running_vm

    # Stop the VM.
    assert provider_obj.stop(vm_name) is True
    assert provider_obj.wait_for_status(vm_name, provider_cfg.stopped_status, timeout=600) is True

    # Delete the VM.
    assert provider_obj.delete(vm_name) is True
    # After deletion the VM should no longer appear in the provider's list.
    assert not provider_obj.exists(vm_name)
