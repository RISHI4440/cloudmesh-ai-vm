"""Phase B – Verify that a VM can be started and is reachable.

The ``running_vm`` fixture (defined in ``tests/smoke/conftest.py``) starts a VM
once per provider and ensures it reaches the expected running state.  Here we
simply assert that the provider reports the VM as existing.
"""


def test_vm_is_running(running_vm, provider_obj):
    vm_name, _, _ = running_vm
    # ``exists`` checks the provider's VM list for the given name.
    assert provider_obj.exists(vm_name) is True
