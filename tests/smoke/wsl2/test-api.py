"""WSL2‑specific smoke test that imports the Phase A‑E API tests.

WSL2 does not have a dedicated CLI binary named ``wsl2``; instead the Windows
Subsystem for Linux is accessed via the ``wsl`` (or ``wsl.exe``) command.
This wrapper mirrors the Multipass approach, pulling in the generic API tests
and providing a ``provider_cfg`` fixture that selects the
WSL2 configuration from ``PROVIDER_CONFIGS``.
The tests are skipped when neither ``wsl`` nor ``wsl.exe`` is available.
"""

import pytest
import shutil

# Import utilities for the WSL2 provider
from ..lifecycle_unified import ProviderTestConfig, PROVIDER_CONFIGS

# Re‑export API phase tests for pytest discovery.
from ..api.test_a_provider import *  # noqa: F401,F403
from ..api.test_b_start import *  # noqa: F401,F403
from ..api.test_c_key_mgmt import *  # noqa: F401,F403
from ..api.test_d_shelve import *  # noqa: F401,F403
from ..api.test_e_cleanup import *  # noqa: F401,F403

# Skip the entire module if the WSL executable is not present.
pytestmark = pytest.mark.skipif(
    shutil.which("wsl") is None and shutil.which("wsl.exe") is None,
    reason="WSL executable not found – skipping WSL2 smoke tests.",
)


@pytest.fixture(scope="session")
def provider_cfg() -> ProviderTestConfig:
    """Return the :class:`ProviderTestConfig` for the WSL2 provider.

    The configuration is taken from ``PROVIDER_CONFIGS``.  If WSL2 is not
    configured, the fixture fails with a clear message.
    """
    for cfg in PROVIDER_CONFIGS:
        if cfg.name == "wsl2":
            return cfg
    pytest.fail("WSL2 provider configuration not found in PROVIDER_CONFIGS")
