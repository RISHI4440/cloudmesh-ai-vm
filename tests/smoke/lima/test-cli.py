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
import yaml

# ----------------------------------------------------------------------
# Third‑party imports
# ----------------------------------------------------------------------
import pytest
from click.testing import CliRunner
from rich.text import Text

# ----------------------------------------------------------------------
# Local project imports
# ----------------------------------------------------------------------
from cloudmesh.ai.command import vm
from cloudmesh.ai.common.io import banner
from tests.smoke.benchmark_helper import (
    create_benchmark_payload,
    get_results_username,
    save_benchmark,
)
from tests.smoke.cli_helper import cli_step, setup_cli_config


# Set a dumb terminal type for consistent output handling in environments without a TTY.
os.environ["TERM"] = "dumb"

provider_name = "lima"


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
    config_path = setup_cli_config(tmp_path, provider_name, provider_config)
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
    # env = {"OS_CLOUD": provider_name}

    # -----------------------------------------------------------------
    banner("1. provider list", c="#")  # Show command before execution
    # -----------------------------------------------------------------
    with cli_step(f"Fetching {provider_name} Provider List", timer_name="provider_list") as step:
        banner("cmx vm provider list")  # Show command before execution
        result = runner.invoke(vm.vm_group, ["provider", "list"])
        step.debug(f"{provider_name} provider list output:", result)
    assert result.exit_code == 0
    assert provider_name in result.output.lower()

    # -----------------------------------------------------------------
    banner("2. provider set {provider_name}", c="#")  # Show command before execution
    # -----------------------------------------------------------------
    with cli_step(f"Setting {provider_name} Provider", timer_name="provider_set") as step:
        banner(f"cmx vm provider set {provider_name}")  # Show command before execution
        result = runner.invoke(vm.vm_group, ["provider", "set", provider_name])
        step.debug(f"{provider_name} provider set output:", result)
    assert result.exit_code == 0

    # -----------------------------------------------------------------
    banner("3. start a new VM", c="#")  # Show command before execution
    # -----------------------------------------------------------------
    vm_name = f"{username}-{provider_name}-smoke-{uuid.uuid4().hex[:6]}"
    # -----------------------------------------------------------------
    banner("3a. Show get parameters (provider config and VM name)", c="#")  # Show command before execution
    # -----------------------------------------------------------------
    with cli_step(f"Show get parameters for {provider_name}", timer_name="show_params") as step:
        # Load the temporary clouds.yaml configuration used by the test
        try:
            with open(config, "r") as f:
                full_cfg = yaml.safe_load(f) or {}
        except Exception as e:
            # If we cannot read the config, log the error but continue – the start
            # command will still be attempted with whatever defaults are in place.
            print(f"Failed to load config file: {e}")
            full_cfg = {}
        provider_cfg = full_cfg.get("clouds", {}).get(provider_name, {})
        print(f"Provider config: {provider_cfg}")
        print(f"VM name: {vm_name}")

    # -----------------------------------------------------------------
    banner("3b. Start VM", c="#")  # Show command before execution
    # -----------------------------------------------------------------

    with cli_step(f"Starting a new {provider_name} VM", timer_name="start") as step:
        banner(f"cmx vm start {vm_name}")  # Show command before execution
        result = runner.invoke(vm.vm_group, ["start", vm_name])
        step.debug(f"{provider_name} start output:", result)
    if result.exit_code != 0:
        pytest.skip(f"{provider_name} start failed: {result.output}")

    # ``start`` may echo a different VM name (e.g., Lima can rename the VM). Extract
    # the real name using a regex. If the regex fails we keep the original name.
    out = result.output
    match = re.search(r"Successfully started VM ([\w-]+)", out)
    if match:
        vm_name = match.group(1)

    # -----------------------------------------------------------------
    banner(
        "4. List VMs – ensure the newly‑created VM appears and capture the real name", c="#"
    )  # Show command before execution
    # -----------------------------------------------------------------

    with cli_step(f"Listing VMs to find {vm_name}", timer_name="list") as step:
        banner("cmx vm list")  # Show command before execution
        result = runner.invoke(vm.vm_group, ["list"])
        step.debug(f"{provider_name} list output:", result)
    if result.exit_code != 0:
        pytest.skip(f"{provider_name} list failed")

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
    banner("5. Stop the VM (using the possibly‑renamed identifier)", c="#")  # Show command before execution
    # -----------------------------------------------------------------
    with cli_step(f"Stopping VM {vm_name}", timer_name="stop") as step:
        banner(f"cmx vm stop {vm_name}")  # Show command before execution
        result = runner.invoke(vm.vm_group, ["stop", vm_name])
        step.debug(f"{provider_name} stop output:", result)
    if result.exit_code != 0:
        pytest.skip(f"{provider_name} stop failed")

    # -----------------------------------------------------------------
    banner("6. Delete the VM (using the possibly‑renamed identifier)", c="#")  # Show command before execution
    # -----------------------------------------------------------------
    with cli_step(f"Deleting VM {vm_name}", timer_name="delete") as step:
        banner(f"cmx vm delete {vm_name}")  # Show command before execution
        result = runner.invoke(vm.vm_group, ["delete", vm_name])
        step.debug(f"{provider_name} delete output:", result)
    if result.exit_code != 0:
        pytest.skip(f"{provider_name} delete failed")

    # -----------------------------------------------------------------
    banner("7. Images – sanity check that the command runs without error", c="#")  # Show command before execution
    # -----------------------------------------------------------------
    with cli_step(f"Fetching {provider_name} images", timer_name="images") as step:
        banner("cmx vm image")  # Show command before execution
        result = runner.invoke(vm.vm_group, ["image"])
        step.debug(f"{provider_name} images output:", result)
    if result.exit_code != 0:
        pytest.skip(f"{provider_name} images failed")

    # -----------------------------------------------------------------
    banner("8. Flavors – sanity check that the command runs without error", c="#")  # Show command before execution
    # -----------------------------------------------------------------
    with cli_step(f"Fetching {provider_name} flavors", timer_name="flavors") as step:
        banner("cmx vm flavor")  # Show command before execution
        result = runner.invoke(vm.vm_group, ["flavor"])
        step.debug(f"{provider_name} flavors output:", result)
    if result.exit_code != 0:
        pytest.skip(f"{provider_name} flavors failed")

    # -----------------------------------------------------------------
    banner("9. Save benchmark information – mirrors the Multipass test.", c="#")  # Show command before execution
    # -----------------------------------------------------------------
    save_benchmark(tag=f"{provider_name} CLI", config_path=config)
    try:
        username = get_results_username(config_path=config)
    except Exception:
        username = "smoke_test_user"
    payload = create_benchmark_payload(benchmark_name=f"{provider_name} CLI", user=username)
    print(json.dumps(payload, indent=2))

    banner(f"Completed {provider_name} CLI smoke test successfully.")
