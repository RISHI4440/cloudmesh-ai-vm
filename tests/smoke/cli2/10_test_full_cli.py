"""Driver module that imports all numbered phase files in order.

Running this file (`pytest -q -vv -s tests/smoke/cli2/10_test_full_cli.py`) will
execute the complete CLI smoke‑test lifecycle for each provider, respecting the
desired ordering (provider list → start → images → flavors → key‑mgmt →
security‑group → ssh‑config → shelve → cleanup).
"""

import importlib

_MODULES_IN_ORDER = [
    "tests.smoke.cli2.01_test_a_provider",
    "tests.smoke.cli2.02_test_b_start",
    "tests.smoke.cli2.03_test_f_images",
    "tests.smoke.cli2.04_test_g_flavors",
    "tests.smoke.cli2.05_test_c_key_mgmt",
    "tests.smoke.cli2.06_test_h_security_group",
    "tests.smoke.cli2.07_test_i_ssh_config",
    "tests.smoke.cli2.08_test_d_shelve",
    "tests.smoke.cli2.09_test_e_cleanup",
]

for _mod in _MODULES_IN_ORDER:
    importlib.import_module(_mod)
