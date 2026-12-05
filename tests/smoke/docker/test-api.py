"""Docker‑specific smoke test that re‑imports the Phase A‑E API test modules.

This wrapper mirrors the Multipass approach: it imports the generic API tests
(``test_a_provider`` … ``test_e_cleanup``) and provides a ``provider_cfg``
fixture that selects the Docker configuration from ``PROVIDER_CONFIGS``.  The
tests are skipped automatically if the ``docker`` CLI is not available.
"""

import pytest
import shutil

# Import utilities for the Docker provider
from ..lifecycle_unified import ProviderTestConfig, PROVIDER_CONFIGS

# Re‑export the API phase tests for pytest discovery.
from ..api.test_a_provider import *  # noqa: F401,F403
from ..api.test_b_start import *  # noqa: F401,F403
from ..api.test_c_key_mgmt import *  # noqa: F401,F403
from ..api.test_d_shelve import *  # noqa: F401,F403
from ..api.test_e_cleanup import *  # noqa: F401,F403

# Skip the entire module if the ``docker`` CLI is not present.
pytestmark = pytest.mark.skipif(
    shutil.which("docker") is None,
    reason="Docker binary not found in PATH – skipping Docker smoke tests.",
)


@pytest.fixture(scope="session")
def provider_cfg() -> ProviderTestConfig:
    """Return the :class:`ProviderTestConfig` for the Docker provider.

    ``PROVIDER_CONFIGS`` (defined in ``tests/smoke/lifecycle_unified``)
    holds the configuration for each provider.
    If Docker is not configured this fixture will ``pytest.fail``
    with a clear message.
    """
    for cfg in PROVIDER_CONFIGS:
        if cfg.name == "docker":
            return cfg
    pytest.fail("Docker provider configuration not found in PROVIDER_CONFIGS")
