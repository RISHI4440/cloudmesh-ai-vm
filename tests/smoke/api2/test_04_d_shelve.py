import pytest


from .banner_signature import banner_signature


@banner_signature
def test_shelve_and_unshelve(simple_vm):
    if not simple_vm.cfg.has_shelve:
        pytest.skip("Provider does not support shelve/unshelve operations")

    # Shelve the VM.
    assert simple_vm.shelve() is True
    assert simple_vm.provider.wait_for_status(simple_vm.vm_name, simple_vm.cfg.stopped_status, timeout=60)

    # Unshelve (start) the VM again.
    assert simple_vm.unshelve() is True
    assert simple_vm.provider.wait_for_status(simple_vm.vm_name, simple_vm.cfg.running_status, timeout=60)
