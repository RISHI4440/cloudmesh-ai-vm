"""Driver module that imports all numbered phase files in order.

Running this file (`pytest -q -vv -s tests/smoke/cli2/10_test_full_cli.py`) will
execute the complete CLI smoke‑test lifecycle for each provider, respecting the
desired ordering (provider list → start → images → flavors → key‑mgmt →
security‑group → ssh‑config → shelve → cleanup).
"""

import importlib

_MODULES_IN_ORDER = [
    "tests.smoke.cli2.test_01_a_provider",
    "tests.smoke.cli2.test_02_b_start",
    "tests.smoke.cli2.test_03_f_images",
    "tests.smoke.cli2.test_04_g_flavors",
    "tests.smoke.cli2.test_05_c_key_mgmt",
    "tests.smoke.cli2.test_06_h_security_group",
    "tests.smoke.cli2.test_07_i_ssh_config",
    "tests.smoke.cli2.test_08_d_shelve",
    "tests.smoke.cli2.test_09_e_cleanup",
]

for _mod in _MODULES_IN_ORDER:
    importlib.import_module(_mod)
