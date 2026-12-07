# Wrapper importing all phase modules so that ``pytest -q tests/smoke/api2/test_full_smoke.py``
# runs the full provider lifecycle.

from . import test_01_a_provider  # noqa: F401
from . import test_02_b_start  # noqa: F401
from . import test_03_c_key_mgmt  # noqa: F401
from . import test_04_d_shelve  # noqa: F401
from . import test_05_e_cleanup  # noqa: F401
