from .banner_signature import banner_signature


@banner_signature
def test_vm_is_running(simple_vm):
    # The fixture already ensured the VM is running, but we double‑check.
    assert simple_vm.provider.exists(simple_vm.vm_name) is True


@banner_signature
def test_ensure_running(simple_vm):
    # Explicit call to the helper – should return True.
    assert simple_vm.ensure_running() is True
