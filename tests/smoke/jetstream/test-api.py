"""Jetstream‑specific smoke test that imports the Phase A‑E API tests.

The generic API tests are imported from ``tests/smoke/api`` and executed
against the Jetstream provider configuration defined in ``PROVIDER_CONFIGS``.
This mirrors the pattern used for Multipass and Docker, providing a
``provider_cfg`` fixture and a ``pytestmark`` that skips the tests when the
required ``openstack`` CLI is unavailable.
"""

import pytest
import shutil

# Import utilities for the Jetstream provider
from ..lifecycle_unified import ProviderTestConfig, PROVIDER_CONFIGS

# Re‑export the API phase tests for pytest discovery.
from ..api.test_a_provider import *  # noqa: F401,F403
from ..api.test_b_start import *  # noqa: F401,F403
from ..api.test_c_key_mgmt import *  # noqa: F401,F403
from ..api.test_d_shelve import *  # noqa: F401,F403
from ..api.test_e_cleanup import *  # noqa: F401,F403

# Skip the entire module if the OpenStack CLI is not present.
pytestmark = pytest.mark.skipif(
    shutil.which("openstack") is None,
    reason="OpenStack CLI not found – skipping Jetstream smoke tests.",
)


@pytest.fixture(scope="session")
def provider_cfg() -> ProviderTestConfig:
    """Return the :class:`ProviderTestConfig` for the Jetstream provider.

    The configuration is taken from ``PROVIDER_CONFIGS``. If Jetstream is not
    configured, the fixture fails with a clear message.
    """
    for cfg in PROVIDER_CONFIGS:
        if cfg.name == "jetstream":
            return cfg
    pytest.fail("Jetstream provider config not found in PROVIDER_CONFIGS")
