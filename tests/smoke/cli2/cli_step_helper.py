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
from cloudmesh.ai.vm.state_manager import StateManager


@contextmanager
def using_config(path: str):
    """Temporarily replace the ``StateManager`` used by ``vm.state``.

    The original ``cli_step_helper`` implementation attempted to mutate a
    non‑existent ``CONFIG_PATH`` attribute on ``vm.state`` and called a missing
    ``load_config`` method.  The ``StateProxy`` provided by the ``cloudmesh``
    library encapsulates a ``StateManager`` instance that knows the location of
    the configuration file.  To switch the configuration for a test we replace
    the underlying manager with a new ``StateManager`` that points at the
    temporary ``clouds.yaml`` file and restore the original manager afterwards.
    """
    # Preserve the original manager so we can restore it later.
    original_manager = vm.state._manager  # Access the private attribute – acceptable for test helpers.
    # Create a new manager for the temporary config path.
    new_manager = StateManager(path)
    vm.state.set_manager(new_manager)
    try:
        yield
    finally:
        # Restore the original manager to avoid side‑effects on other tests.
        vm.state.set_manager(original_manager)


def run_cli(config_path: str, runner, *args):
    """Execute a Cloudmesh CLI command using ``CliRunner``.

    The helper ensures that the ``OS_CLOUD`` environment variable does not leak
    between test runs. Some commands (e.g. ``provider set``) set ``OS_CLOUD`` as a
    side‑effect, which would cause subsequent CLI invocations to use the stale
    value instead of the provider defined in ``clouds.yaml``. We therefore clear
    the variable before the command and restore it afterwards.
    """
    import os

    # Preserve any existing OS_CLOUD value and temporarily unset it.
    original_os_cloud = os.environ.pop("OS_CLOUD", None)
    try:
        with using_config(config_path):
            return runner.invoke(vm.vm_group, list(args))
    finally:
        # Restore the original value if it existed, otherwise ensure the variable is removed.
        if original_os_cloud is not None:
            os.environ["OS_CLOUD"] = original_os_cloud
        else:
            # The command may have set OS_CLOUD – clear it to avoid leaking state to later tests.
            os.environ.pop("OS_CLOUD", None)


# Export the public symbols of this helper module.  Including ``cli_step`` and
# ``setup_cli_config`` here ensures they are considered "used" by static analysis
# tools even though they are primarily re‑exported for external consumption.
__all__ = [
    "using_config",
    "run_cli",
    "cli_step",
    "setup_cli_config",
]
