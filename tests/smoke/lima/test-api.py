"""Lima‑specific smoke test that re‑imports the Phase A‑E API test modules.

Lima does not support all features (e.g., key management), but the generic API
tests already guard those operations with ``skipif`` based on the provider
configuration.  This wrapper mirrors the Multipass pattern: it re‑exports the
API phase tests and supplies a ``provider_cfg`` fixture that selects the Lima
configuration from ``PROVIDER_CONFIGS``.  The module is skipped entirely when
neither ``lima`` nor ``limactl`` is available on the system.
"""

import pytest
import shutil

# Import utilities for the Lima provider
from ..lifecycle_unified import ProviderTestConfig, PROVIDER_CONFIGS

# Re‑export API phase tests for pytest discovery.
from ..api.test_a_provider import *  # noqa: F401,F403
from ..api.test_b_start import *  # noqa: F401,F403
from ..api.test_c_key_mgmt import *  # noqa: F401,F403
from ..api.test_d_shelve import *  # noqa: F401,F403
from ..api.test_e_cleanup import *  # noqa: F401,F403

# Skip the entire module if the Lima binary is not present.
pytestmark = pytest.mark.skipif(
    shutil.which("lima") is None and shutil.which("limactl") is None,
    reason="Lima binary not found – skipping Lima smoke tests.",
)


@pytest.fixture(scope="session")
def provider_cfg() -> ProviderTestConfig:
    """Return the :class:`ProviderTestConfig` for the Lima provider.

    The configuration is taken from ``PROVIDER_CONFIGS``.  If Lima is not
    configured, the fixture fails with a clear message.
    """
    for cfg in PROVIDER_CONFIGS:
        if cfg.name == "lima":
            return cfg
    pytest.fail("Lima provider configuration not found in PROVIDER_CONFIGS")
