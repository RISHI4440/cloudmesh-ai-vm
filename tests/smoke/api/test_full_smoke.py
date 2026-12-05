"""Convenient wrapper that imports all Phase A‑E smoke‑test modules.

Running ``pytest -q tests/smoke/api/test_full_smoke.py`` will execute the full
provider lifecycle (the same sequence that the original monolithic smoke test
performed) while still benefiting from the staged implementation.
"""

# Import the phase modules so that pytest discovers their ``test_*`` functions.
from . import test_a_provider  # noqa: F401
from . import test_b_start  # noqa: F401
from . import test_c_key_mgmt  # noqa: F401
from . import test_d_shelve  # noqa: F401
from . import test_e_cleanup  # noqa: F401
