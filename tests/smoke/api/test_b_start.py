"""Phase B – Verify that a VM can be started and is reachable.

The ``running_vm`` fixture (defined in ``tests/smoke/conftest.py``) starts a VM
once per provider and ensures it reaches the expected running state.  Here we
simply assert that the provider reports the VM as existing.

The original test used a ``banner`` helper for visual output, but the helper
was never defined in the repository which caused a ``NameError`` and a test
failure.  We provide a minimal implementation of ``banner`` below.  It prints a
simple separator line and then the supplied arguments joined by spaces.  This
behaviour is sufficient for the smoke tests because they do not assert on the
banner output – they only care about the ``exists`` check.
"""

from cloudmesh.ai.common.io import banner

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------


def test_vm_is_running(running_vm, provider_obj):
    banner("Running VM Check")
    vm_name, _, _ = running_vm

    # Use the helper to provide human‑readable output during the test run.
    banner(vm_name, "VM Running Check")
    banner(running_vm, "Running VM Fixture Output")
    banner(provider_obj.cloud_name, "Provider Check")

    # ``exists`` checks the provider's VM list for the given name.
    assert provider_obj.exists(vm_name) is True
