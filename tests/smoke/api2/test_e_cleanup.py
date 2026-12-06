from .banner_signature import banner_signature
import time


@banner_signature
def test_stop_and_delete(simple_vm):
    # Stop the VM.
    assert simple_vm.stop() is True
    assert simple_vm.provider.wait_for_status(simple_vm.vm_name, simple_vm.cfg.stopped_status, timeout=600)

    # Delete the VM.
    assert simple_vm.delete() is True
    # Confirm it no longer exists.
    # OpenStack deletion is eventually consistent; poll for absence.
    success = False
    for _ in range(12):  # Wait up to 60 seconds
        if not simple_vm.provider.exists(simple_vm.vm_name):
            success = True
            break
        time.sleep(5)
    assert success, f"VM {simple_vm.vm_name} still exists after deletion"
