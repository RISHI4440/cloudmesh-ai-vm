"""Utility decorator for test functions.

When applied to a test, it prints a banner containing the source file name,
the line number where the test function is defined, and the function name.

Note: The decorator is deliberately lightweight and does not modify the return
value of the wrapped function, preserving pytest introspection.

Usage::

    from tests.smoke.cli2.banner_signature import banner_signature

    @banner_signature
    def test_something(...):
        ...

The banner output is produced via :func:`cloudmesh.ai.common.io.banner`, which
already provides the styled header used throughout the existing smoke tests.
"""

from __future__ import annotations

import inspect
import functools
from cloudmesh.ai.common.io import banner


def banner_signature(func):
    """Decorator that prints a banner with file, line and function name.

    Parameters
    ----------
    func: Callable
        The test function to wrap.

    Returns
    -------
    Callable
        Wrapped function that first prints the banner then executes the test.
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        # Resolve source file and line number. ``inspect.getsourcefile`` may return
        # ``None`` for built‑ins or dynamically created objects – fall back to the
        # module name if necessary.
        try:
            filename = inspect.getsourcefile(func) or func.__module__
        except Exception:
            filename = func.__module__
        lineno = getattr(func, "__code__", None)
        lineno = lineno.co_firstlineno if lineno is not None else "?"
        banner(f"{filename}:{lineno} - {func.__name__}")
        return func(*args, **kwargs)

    return wrapper
