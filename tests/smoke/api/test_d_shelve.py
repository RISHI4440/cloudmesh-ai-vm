"""Phase D – Shelve and unshelve a VM (if the provider supports it).

The ``has_shelve`` flag in ``ProviderTestConfig`` indicates whether the provider
exposes ``shelve`` / ``unshelve`` methods.  For providers that do not implement
these operations the test is skipped.
"""

import pytest


def test_shelve_and_unshelve(provider_obj, provider_cfg, running_vm):
    vm_name, _, _ = running_vm

    if not provider_cfg.has_shelve:
        pytest.skip("Provider does not support shelve/unshelve operations")

    # Shelve (stop) the VM.
    assert provider_obj.shelve(vm_name) is True
    assert provider_obj.wait_for_status(vm_name, provider_cfg.stopped_status, timeout=60) is True

    # Unshelve (start) the VM again.
    assert provider_obj.unshelve(vm_name) is True
    assert provider_obj.wait_for_status(vm_name, provider_cfg.running_status, timeout=60) is True
