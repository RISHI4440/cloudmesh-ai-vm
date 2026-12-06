# API2 Smoke Test Suite

## Project Description

`api2` is a sub‑module of the **cloudmesh‑ai‑vm** project that provides a fast,
lightweight smoke‑test suite for cloud providers. It focuses on verifying the
core lifecycle operations (phases A‑E) using a deterministic fixture (`SimpleVM`),
making it suitable for continuous integration pipelines and rapid sanity checks.
The suite mirrors the original `api` smoke tests but eliminates heavy fixture
machinery, resulting in quicker execution and lower resource consumption.

This directory contains a lightweight **api2** smoke‑test suite that mirrors the
original lifecycle phases (A‑E) but replaces the heavy fixture gymnastics with a
single, deterministic `simple_vm` fixture.  The suite is intended for quick
verification of a provider’s basic functionality while keeping the test code
compact and easy to run.

## Quick Start

Run the full API2 smoke‑test suite with a single command:

```bash
PYTHONPATH=. pytest -q -vv -s tests/smoke/api2
```

This will execute all phases (A‑E) for every provider listed in your `clouds.yaml`.

## Prerequisites

- Python 3.15.2 (required)
- `cloudmesh‑ai‑vm` installed in editable mode (`pip install -e .`).
- `pytest` (installed via the repository `requirements.txt`).
- A valid `~/.config/cloudmesh/clouds.yaml`. The default cloud can be set with:

```bash
cmx vm cloud set <provider>
```

For example:

```bash
cmx vm cloud set multipass
```

See the top‑level [README](../README.md) for more details on configuring clouds.

---

### Appendix – Pytest command‑line options

Below is a quick reference for the three flags that appear throughout this README.  They can be combined in any order (e.g. `pytest -q -vv -s …`).

* **`-q`** – *quiet* mode.
  * Suppresses the normal pytest header and the long list of collected tests.
  * Shows only a single character per test (`.` for pass, `F` for fail, `s` for skip, …), resulting in a very compact output.
  * Handy when you want a quick overview of success/failure without the extra verbosity.

* **`-v`** – *verbose* mode.
  * Prints the full name (module, class, function) of each test as it runs.
  * Using `-vv` (or `-vvv`) makes the output *very* verbose – pytest also displays fixture setup/teardown information and more detailed progress.
  * Useful when you need to see exactly which test is executing, especially in parametrized suites.

* **`-s`** – *disable output capture*.
  * By default pytest captures everything written to `stdout`/`stderr` and only shows it on failure.
  * With `-s` (or `--capture=no`) all `print` statements, banner output, and logs appear immediately on the console.
  * Essential for debugging because the `@banner_signature` decorator and any debugging `print`s in fixtures become visible.

When used together (`-q -vv -s`), you keep the concise progress line from `-q` while still getting the detailed per‑test information, banner headers, fixture logs, and full tracebacks provided by `-vv` and `-s`.

### Overview

* **Simplified fixture** – `simple_vm` creates (or re‑uses) a deterministic VM for
  the entire test session.  The VM is **not** deleted automatically; the final
  Phase E test (`test_e_cleanup.py`) performs the cleanup.
* **Per‑test timer** – The original benchmark timer is retained.  Timing data is
  stored under keys of the form `"<provider>_<test_name>"` via
  `cloudmesh.ai.common.stopwatch.StopWatch`.
* **Banner** – Every test function is decorated with `@banner_signature`
  (formerly `@banner_pragma`).  The decorator prints a banner that includes the
  source file, line number, and test name before the test runs.  This provides a
  clear visual marker in the test output without cluttering the test bodies.
* **Phase granularity** – Each lifecycle phase lives in its own test module:

  | File                     | Phase | Description |
  |--------------------------|-------|-------------|
  | `test_a_provider.py`     | A     | Provider requirements, image listing |
  | `test_b_start.py`        | B     | VM running verification |
  | `test_c_key_mgmt.py`     | C     | SSH‑key upload / verify / delete |
  | `test_d_shelve.py`       | D     | Shelve / unshelve (skipped if unsupported) |
  | `test_e_cleanup.py`      | E     | Stop & delete the VM |

A convenience wrapper `test_full_smoke.py` imports all phase modules so that a
single pytest invocation runs the full lifecycle in order.

---

### How to Run the Tests

### 1. Run a whole phase (i.e. an entire test file)

```bash
pytest -q -vv -s tests/smoke/api2/test_a_provider.py   # Phase A
pytest -q -vv -s tests/smoke/api2/test_b_start.py      # Phase B
pytest -q -vv -s tests/smoke/api2/test_c_key_mgmt.py   # Phase C
pytest -q -vv -s tests/smoke/api2/test_d_shelve.py     # Phase D (skip if unsupported)
pytest -q -vv -s tests/smoke/api2/test_e_cleanup.py    # Phase E
```

`-q` produces the compact ``.``/``F`` output you already see in the suite.  Adding
`-vv -s` (as demonstrated above) will keep the quiet output while also showing the
banner, fixture logs, and full traceback information.  Omit `-vv -s` if you prefer the
minimal output, or keep only `-q` if you want the most concise result.

### 2. Run a specific test function

Each file contains several test functions (often parametrized).  You can target a
single function directly:

```bash
# Example – only the "provider requirements" test for the *chameleon* cloud
pytest -q -vv -s tests/smoke/api2/test_a_provider.py::test_provider_requirements[chameleon]

# Example – only the "ensure VM is running" check in Phase B
pytest -q -vv -s tests/smoke/api2/test_b_start.py::test_vm_is_running
```

If a test is parametrized (the majority of Phase A tests are), you can either:

* **Select a specific parameter** as shown above (`[chameleon]`, `[jetstream]`, …),
* **Run the function for all parameters** by omitting the bracketed part:

```bash
pytest -q -vv -s tests/smoke/api2/test_a_provider.py::test_provider_requirements
```

### 3. Filter by name pattern

`-k` allows you to run any test whose node id contains a given substring:

```bash
# All tests whose name contains "key_mgmt" (Phase C)
pytest -q -vv -s -k key_mgmt

# Only the "upload_key" test from Phase C
pytest -q -vv -s -k test_upload_key
```

### 4. Run the full lifecycle with the wrapper

If you want to execute the entire provider lifecycle in a single command, use the
wrapper module:

```bash
pytest -q -vv -s tests/smoke/api2/test_full_smoke.py
```

The wrapper simply imports all phase modules, preserving the order **A → B → C →
 D → E**.

---

### Verbose Output (`-vv`)

By default the examples in this README use the `-q` (quiet) flag to keep the output compact.  When developing new tests or debugging failures you will often want **more detailed output**.  Adding the `-vv` flag **in addition to** `-q` **and** the `-s` flag (i.e. `-q -vv -s`) provides the following benefits:

* **Shows the banner printed by `@banner_signature`** – With `-q` pytest captures stdout, so the banner header is hidden.  Adding `-vv` (or `-s`) forces pytest to display the captured output, making it easy to verify that the correct file/line/test name is being printed.
* **Displays full tracebacks and local variable information** – This is useful when a test fails and you need to see the exact point of failure.
* **Reveals fixture setup/teardown logs** – Any `print` statements inside fixtures (e.g., the `simple_vm` fixture’s banner messages) become visible, helping you understand the order of operations.
* **Shows `StopWatch` timing information** – The `StopWatch` class writes its timing results to the console when the test ends; `-vv` ensures those lines are not suppressed.

Example usage:

```bash
# Run the full lifecycle with verbose output (quiet + verbose + no capture)
pytest -q -vv -s tests/smoke/api2/test_full_smoke.py

# Run a single phase with verbose output (quiet + verbose + no capture)
pytest -q -vv -s tests/smoke/api2/test_a_provider.py
```

If you prefer to see the output without any pytest capture at all, you can also use `-s` (or `--capture=no`), which behaves similarly to `-vv` for stdout.

---

### Notes & Tips

* **Banner output** – The `banner_signature` decorator prints something like:

  ```
  # ----------------------------------------------------------------------
  # <path>:<line> - <test_name>
  # ----------------------------------------------------------------------
  ```

  This aids log inspection and debugging.
* **Timer data** – Timing information is stored in the global `StopWatch`
  instance.  You can query it programmatically if you need to generate custom
  reports.
* **Phase D** – The shelve/unshelve tests are automatically skipped for providers
  that do not advertise `cfg.has_shelve`.

---

### Adding New Tests

When extending the `api2` suite with additional checks, follow these guidelines to keep the suite consistent and lightweight:

1. **Decide the phase** – If the test belongs to an existing lifecycle phase, add it to the corresponding file (`test_a_provider.py`, `test_b_start.py`, etc.).  For a brand‑new phase, create a new test file named `test_f_<name>.py` (or any `test_*.py` that fits alphabetically) and add an entry to the table in the *Overview* section.

2. **File naming** – Test modules must start with `test_` so that pytest automatically discovers them.

3. **Imports** – At the top of the file include the standard imports:
   ```python
   import pytest
   from .banner_signature import banner_signature
   # Import any additional helpers needed, e.g.:
   # from ..lifecycle_unified import some_helper
   ```

 4. **Use the `simple_vm` fixture** – The `simple_vm` fixture is defined in
     `tests/smoke/api2/simple_vm.py` and returns an instance of the `SimpleVM`
     helper class. The instance provides:
     - `provider`: the provider object (e.g., OpenStack, Multipass).
     - `cfg`: configuration object containing provider‑specific settings.
     - `pub_key` / `priv_key`: paths to the public and private SSH keys.
     - `vm_name`: the deterministic VM name used throughout the suite.

     All tests should accept `simple_vm` as an argument. Example:

    ```python
    @banner_signature
    def test_my_new_check(simple_vm):
        # Verify the VM has a public IP address
        assert simple_vm.provider.get_public_ip(simple_vm.vm_name) is not None
    ```

5. **Parameterization** – The `simple_vm` fixture is already invoked once per enabled provider, so your test will run for each cloud automatically.  Add extra `@pytest.mark.parametrize` only when you need to iterate over a separate data set that is not covered by the fixture.

6. **Banner** – Decorate every test function with `@banner_signature`.  This prints a header with file, line, and test name, making the output easier to follow.

7. **Keep tests fast** – The goal of the `api2` suite is a quick sanity check, so avoid long‑running operations.  Prefer the lightweight helpers already present in `SimpleVM` or the utilities in `tests/smoke/lifecycle_unified.py`.

8. **Update the full‑suite wrapper (optional)** – If the new test file should be part of the combined lifecycle run, import it in `test_full_smoke.py`:
   ```python
   from . import test_f_my_new_phase  # noqa: F401
   ```

9. **Run the suite** – After adding the test, execute `pytest -q tests/smoke/api2` or target the specific file/function to verify it works.

Following these steps ensures new tests adhere to the existing pattern and keep the suite maintainable.

### Troubleshooting

1. **Import errors** – Ensure you run pytest from the repository root or have the
   repository on your `PYTHONPATH`.  The commands above invoke pytest from the
   root, which handles imports correctly.
2. **Missing provider** – If a cloud is disabled in your `clouds.yaml`, the
   corresponding parametrized test will be skipped with a clear message.
3. **Banner not displayed** – Verify that `cloudmesh.ai.common.io.banner` is
   available (it is part of the core package).  The decorator falls back to the
   module name if the source file cannot be resolved.

---
