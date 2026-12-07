# CLI2 Smoke‑Test Suite

## Overview
The `cli2` directory contains a lightweight smoke‑test suite that exercises the Cloudmesh CLI lifecycle (phases A‑E) using the **CLI‑only** approach.  Each test file is prefixed with a two‑digit number (`01_`, `02_`, …) to enforce the execution order.

## Running the Suite
```bash
PYTHONPATH=. pytest -q -vv -s tests/smoke/cli2
```
Or run the driver module which imports the phases in the correct order:
```bash
PYTHONPATH=. pytest -q -vv -s tests/smoke/cli2/10_test_full_cli.py
```

## Adding a New Provider
1. Edit `tests/smoke/cli2/provider_params.py` and add a new entry to `PROVIDER_DEFAULTS` with any required defaults and optional capability flags (`has_key`, `has_shelve`, `has_security_groups`, …).
2. Ensure the provider name is present in the global `ALL_PROVIDERS` list (automatically derived).

## Adding a New Phase
1. Create a new test file named `<NN>_<description>.py` where `<NN>` is the next unused number (e.g., `11_test_new_feature.py`).
2. Implement the test(s) using the existing fixtures (`provider`, `runner`, `cli_cfg`, `provider_info`, etc.).
3. Import the new module in `tests/smoke/cli2/10_test_full_cli.py` at the appropriate location to keep the lifecycle order.

## Benchmark Output
A final benchmark payload is saved by the cleanup phase using `tests/smoke/benchmark_helper.py`. The generated JSON and human‑readable text files are stored in the `cloudmesh-ai-vm-results` repository.

## Coding Style
All strings use double quotes (`"`). Run `black` and `ruff` before committing.
