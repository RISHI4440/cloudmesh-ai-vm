"""Final benchmark test for the API‑2 smoke‑test suite.

This test does not perform any VM operations. Its sole purpose is to trigger the
``provider_obj`` fixture defined in ``tests/smoke/conftest.py``.  That fixture is
session‑scoped and, after yielding the provider instance, writes a benchmark file
using :func:`tests.smoke.benchmark_helper.save_benchmark`.  By including this
test file the benchmark step is executed after all other API‑2 phases (A‑E) have
completed.

The test simply asserts that the fixture provides a non‑``None`` provider object –
the benchmark persistence happens in the fixture's teardown phase.
"""

# ``pytest`` is not directly used in this module because the test only exercises the
# ``provider_obj`` fixture for its side‑effect of persisting benchmark data.  The
# import was previously flagged by Flake8 (F401) as unused.  Removing it eliminates
# the warning without affecting functionality.


def test_benchmark_output(provider_obj):
    """Invoke the ``provider_obj`` fixture to persist benchmark data.

    The ``provider_obj`` fixture yields a provider instance and, once the test
    finishes, writes the benchmark payload.  A trivial assertion ensures the
    fixture is correctly injected.
    """
    # The fixture should return a provider instance; we only need to confirm it
    # is truthy so the test passes and the fixture's finalizer runs.
    assert provider_obj is not None
