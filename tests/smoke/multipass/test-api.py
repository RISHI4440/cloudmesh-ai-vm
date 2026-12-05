"""
Multipass‑specific smoke test that re‑uses the staged API test modules.

The original monolithic ``tests/smoke/multipass/test-smoke.py`` was removed in
favor of a more granular approach.  This wrapper re‑imports the Phase A‑E
tests from ``tests/smoke/api`` and forces the ``provider_cfg`` fixture to use
the Multipass configuration only.  This allows developers to run a full lifecycle
test for Multipass with a single command while still benefiting from the modular
structure.
"""

import pytest
import shutil

# Import utilities for the Multipass provider
from ..lifecycle_unified import ProviderTestConfig, PROVIDER_CONFIGS

# Re‑export the phase test functions so that pytest discovers them in this module.
from ..api.test_a_provider import *  # noqa: F401,F403
from ..api.test_b_start import *  # noqa: F401,F403
from ..api.test_c_key_mgmt import *  # noqa: F401,F403
from ..api.test_d_shelve import *  # noqa: F401,F403
from ..api.test_e_cleanup import *  # noqa: F401,F403

# ---------------------------------------------------------------------------
# Skip the entire module if the ``multipass`` binary is not available.
# ---------------------------------------------------------------------------
pytestmark = pytest.mark.skipif(
    shutil.which("multipass") is None,
    reason="Multipass binary not found in PATH – skipping Multipass smoke tests.",
)

# ---------------------------------------------------------------------------
# Provide a ``provider_cfg`` fixture that yields only the Multipass config.
# This overrides the parametrised ``provider_cfg`` fixture from ``tests/smoke``
# conftest and ensures that all imported API tests target Multipass.
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def provider_cfg() -> ProviderTestConfig:
    """Return the :class:`ProviderTestConfig` for the Multipass provider.

    If the configuration cannot be located the test suite will fail with a
    clear message.
    """
    for cfg in PROVIDER_CONFIGS:
        if cfg.name == "multipass":
            return cfg
    pytest.fail("Multipass provider configuration not found in PROVIDER_CONFIGS")
