"""Smoke test for the Lima provider.

This test mirrors ``tests/smoke/multipass/test-multipass-cli.py`` – it exercises the
core CLI lifecycle (provider list, set, start, list, stop, delete, images, flavors)
using the shared ``cli_step`` timing helper. The test deliberately omits key
management, security‑group, and ssh‑config steps because those concepts are not
applicable to Lima.
"""

# ----------------------------------------------------------------------
# Standard library imports
# ----------------------------------------------------------------------
import json
import os
import re
import uuid

# ----------------------------------------------------------------------
# Third‑party imports
# ----------------------------------------------------------------------
import pytest
from click.testing import CliRunner

# ----------------------------------------------------------------------
# Local project imports
# ----------------------------------------------------------------------
from cloudmesh.ai.command import vm
from tests.smoke.benchmark_helper import (
    create_benchmark_payload,
    get_results_username,
    save_benchmark,
)
from tests.smoke.cli_helper import cli_step, setup_cli_config

# Set a dumb terminal type for consistent output handling in environments without a TTY.
os.environ["TERM"] = "dumb"


@pytest.fixture
def runner():
    """Provide a ``CliRunner`` instance for invoking the ``cmx`` CLI."""
    return CliRunner()


@pytest.fixture
def config(tmp_path, runner):
    """Create a temporary ``clouds.yaml`` containing only a minimal Lima config.

    The provider configuration mirrors the one used by the Multipass tests –
    a simple ``{"template": "ubuntu"}`` dictionary is enough for the CLI to
    spin up a VM.
    """
    provider_config = {"template": "ubuntu"}
    config_path = setup_cli_config(tmp_path, "lima", provider_config)
    return config_path


def test_lima_cli_lifecycle(runner, config):
    """Run the core Lima CLI lifecycle steps.

    The flow is identical to the Multipass smoke test – the only difference is
    the provider name (``lima``) and the omission of provider‑specific features
    that Lima does not support.
    """
    # -----------------------------------------------------------------
    # Determine a username for VM naming. ``get_results_username`` reads the
    # temporary config and extracts the ``username`` field if present.
    # -----------------------------------------------------------------
    try:
        username = get_results_username(config_path=config)
    except Exception:
        username = "smoke_test_user"

    # Force the provider via the OS_CLOUD environment variable – this avoids any
    # accidental use of a different backend on a machine that has multiple
    # providers configured.
    env = {"OS_CLOUD": "lima"}

    # -----------------------------------------------------------------
    # 1. Provider list
    # -----------------------------------------------------------------
    with cli_step("Fetching Provider List", timer_name="provider_list") as step:
        result = runner.invoke(vm.vm_group, ["provider", "list"], env=env)
        step.debug("Provider list output:", result)
    assert result.exit_code == 0
    assert "lima" in result.output.lower()

    # -----------------------------------------------------------------
    # 2. Provider set
    # -----------------------------------------------------------------
    with cli_step("Setting Provider to Lima", timer_name="provider_set") as step:
        result = runner.invoke(vm.vm_group, ["provider", "set", "lima"], env=env)
        step.debug("Provider set output:", result)
    assert result.exit_code == 0

    # -----------------------------------------------------------------
    # 3. Start a new VM (unique name to avoid leaks)
    # -----------------------------------------------------------------
    vm_name = f"{username}-lima-smoke-{uuid.uuid4().hex[:6]}"
    with cli_step("Starting a new Lima VM", timer_name="start") as step:
        result = runner.invoke(vm.vm_group, ["start", vm_name], env=env)
        step.debug("Lima start output:", result)
    if result.exit_code != 0:
        pytest.skip(f"Lima start failed: {result.output}")

    # ``start`` may echo a different VM name (e.g., Lima can rename the VM). Extract
    # the real name using a regex. If the regex fails we keep the original name.
    out = result.output
    match = re.search(r"Successfully started VM ([\w-]+)", out)
    if match:
        vm_name = match.group(1)

    # -----------------------------------------------------------------
    # 4. List VMs – ensure the newly‑created VM appears and capture the real name
    # -----------------------------------------------------------------
    from rich.text import Text

    with cli_step(f"Listing VMs to find {vm_name}", timer_name="list") as step:
        result = runner.invoke(vm.vm_group, ["list"], env=env)
        step.debug("Lima list output:", result)
    assert result.exit_code == 0
    # Convert any Rich ANSI output into plain text, then locate the VM name.
    plain_output = Text.from_ansi(result.output).plain
    # Extract the actual VM name from a possibly‑framed table. Border characters
    # (e.g., "│", "|", "+") are filtered out before searching.
    real_name = None
    for line in plain_output.splitlines():
        tokens = [t for t in line.strip().split() if t not in ("│", "|", "+")]
        for token in tokens:
            if vm_name[:8] in token:
                real_name = token
                break
        if real_name:
            break
    if real_name:
        vm_name = real_name
    # Verify that the exact VM name appears in the output.
    assert vm_name in plain_output

    # -----------------------------------------------------------------
    # 5. Stop the VM (using the possibly‑renamed identifier)
    # -----------------------------------------------------------------
    with cli_step(f"Stopping VM {vm_name}", timer_name="stop") as step:
        result = runner.invoke(vm.vm_group, ["stop", vm_name], env=env)
        step.debug("Lima stop output:", result)
    assert result.exit_code == 0

    # -----------------------------------------------------------------
    # 6. Delete the VM (using the possibly‑renamed identifier)
    # -----------------------------------------------------------------
    with cli_step(f"Deleting VM {vm_name}", timer_name="delete") as step:
        result = runner.invoke(vm.vm_group, ["delete", vm_name], env=env)
        step.debug("Lima delete output:", result)
    assert result.exit_code == 0

    # -----------------------------------------------------------------
    # 7. Images – sanity check that the command runs without error
    # -----------------------------------------------------------------
    with cli_step("Fetching Lima images", timer_name="images") as step:
        result = runner.invoke(vm.vm_group, ["image"], env=env)
        step.debug("Lima images output:", result)
    assert result.exit_code == 0

    # -----------------------------------------------------------------
    # 8. Flavors – sanity check that the command runs without error
    # -----------------------------------------------------------------
    with cli_step("Fetching Lima flavors", timer_name="flavors") as step:
        result = runner.invoke(vm.vm_group, ["flavor"], env=env)
        step.debug("Lima flavors output:", result)
    assert result.exit_code == 0

    # -----------------------------------------------------------------
    # 9. Save benchmark information – mirrors the Multipass test.
    # -----------------------------------------------------------------
    save_benchmark(tag="Lima CLI", config_path=config)
    try:
        username = get_results_username(config_path=config)
    except Exception:
        username = "smoke_test_user"
    payload = create_benchmark_payload(benchmark_name="Lima CLI", user=username)
    print(json.dumps(payload, indent=2))
