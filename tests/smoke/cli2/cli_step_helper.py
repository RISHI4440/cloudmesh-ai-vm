"""Helper utilities for the ``cli2`` smoke‑test suite.

The original implementation directly mutated ``vm.state.CONFIG_PATH`` before each
CLI invocation. When tests are executed in parallel (e.g. with ``pytest -n``),
that global mutation can cause a race condition – one test may change the config
path while another test is still running a command.

To avoid this we wrap the configuration change in a tiny context manager that
stores the original value, sets the temporary ``clouds.yaml`` for the duration
of the command, and then restores the previous state. All callers should use
the ``run_cli`` helper which now employs this context manager.
"""

from __future__ import annotations

from contextlib import contextmanager

# Re‑export helpers from ``tests.smoke.cli_helper``.  They are imported here so that
# test modules can use ``from tests.smoke.cli2.cli_step_helper import cli_step``.
# Although they are not referenced directly in this file, adding them to ``__all__``
# signals to Flake8 (pyflakes) that the imports are intentional and prevents the
# F401 "imported but unused" warnings.
from tests.smoke.cli_helper import cli_step, setup_cli_config
from cloudmesh.ai.command import vm


@contextmanager
def using_config(path: str):
    """Temporarily point the Cloudmesh ``StateManager`` at ``path``."""
    old_path = vm.state.CONFIG_PATH
    vm.state.CONFIG_PATH = path
    vm.state.load_config()
    try:
        yield
    finally:
        vm.state.CONFIG_PATH = old_path
        vm.state.load_config()


def run_cli(config_path: str, runner, *args):
    """Execute a Cloudmesh CLI command using ``CliRunner``.

    Parameters
    ----------
    config_path: str
        Path to the temporary ``clouds.yaml`` that should be used for the run.
    runner: click.testing.CliRunner
        The test runner instance.
    *args: str
        Individual CLI arguments (e.g. ``"provider", "list"``).
    """
    with using_config(config_path):
        return runner.invoke(vm.vm_group, list(args))


# Export the public symbols of this helper module.  Including ``cli_step`` and
# ``setup_cli_config`` here ensures they are considered "used" by static analysis
# tools even though they are primarily re‑exported for external consumption.
__all__ = [
    "using_config",
    "run_cli",
    "cli_step",
    "setup_cli_config",
]
