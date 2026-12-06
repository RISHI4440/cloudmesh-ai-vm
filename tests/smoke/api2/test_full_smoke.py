# Wrapper importing all phase modules so that ``pytest -q tests/smoke/api2/test_full_smoke.py``
# runs the full provider lifecycle.

from . import test_a_provider  # noqa: F401
from . import test_b_start  # noqa: F401
from . import test_c_key_mgmt  # noqa: F401
from . import test_d_shelve  # noqa: F401
from . import test_e_cleanup  # noqa: F401
