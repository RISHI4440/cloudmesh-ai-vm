"""VirtualBox‑specific smoke test that imports the Phase A‑E API tests.

This file follows the same pattern as the Multipass wrapper: it imports the
generic API tests and provides a ``provider_cfg`` fixture that selects the
VirtualBox configuration from ``PROVIDER_CONFIGS``.  The module is skipped when
the ``VBoxManage`` CLI is not available.
"""

import pytest
import shutil

# Import utilities for the VirtualBox provider
from ..lifecycle_unified import ProviderTestConfig, PROVIDER_CONFIGS

# Re‑export API phase tests for pytest discovery.
from ..api.test_a_provider import *  # noqa: F401,F403
from ..api.test_b_start import *  # noqa: F401,F403
from ..api.test_c_key_mgmt import *  # noqa: F401,F403
from ..api.test_d_shelve import *  # noqa: F401,F403
from ..api.test_e_cleanup import *  # noqa: F401,F403

# Skip the entire module if the VirtualBox CLI is not present.
pytestmark = pytest.mark.skipif(
    shutil.which("VBoxManage") is None,
    reason="VBoxManage binary not found – skipping VirtualBox smoke tests.",
)


@pytest.fixture(scope="session")
def provider_cfg() -> ProviderTestConfig:
    """Return the :class:`ProviderTestConfig` for the VirtualBox provider.

    The configuration is taken from ``PROVIDER_CONFIGS``.  If VirtualBox is not
    configured, the fixture fails with a clear message.
    """
    for cfg in PROVIDER_CONFIGS:
        if cfg.name == "vbox":
            return cfg
    pytest.fail("VirtualBox provider not found in PROVIDER_CONFIGS")
