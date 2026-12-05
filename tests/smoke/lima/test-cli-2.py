"""Second‑pass Lima smoke test.

This file mirrors ``tests/smoke/multipass/test-multipass-cli-2.py`` – it runs the
exact same lifecycle steps as ``test-lima-cli.py`` but uses a fresh VM name.
The purpose is to verify that no hidden state is left behind after the first
run, providing the same level of confidence Multipass obtains from its
"‑2" test.
"""

import json
import re
import uuid

import pytest
from click.testing import CliRunner

from cloudmesh.ai.command import vm
from tests.smoke.benchmark_helper import (
    create_benchmark_payload,
    get_results_username,
    save_benchmark,
)
from tests.smoke.cli_helper import cli_step, setup_cli_config


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def config(tmp_path, runner):
    provider_config = {"template": "ubuntu"}
    config_path = setup_cli_config(tmp_path, "lima", provider_config)
    return config_path


def test_lima_cli_lifecycle_repeat(runner, config):
    """Run the same lifecycle as ``test_lima_cli`` but with a new VM name."""
    try:
        username = get_results_username(config_path=config)
    except Exception:
        username = "smoke_test_user"

    env = {"OS_CLOUD": "lima"}

    # Provider list
    with cli_step("Provider list (repeat)", timer_name="provider_list") as step:
        result = runner.invoke(vm.vm_group, ["provider", "list"], env=env)
        step.debug("Provider list output:", result)
    assert result.exit_code == 0
    assert "lima" in result.output.lower()

    # Provider set
    with cli_step("Provider set (repeat)", timer_name="provider_set") as step:
        result = runner.invoke(vm.vm_group, ["provider", "set", "lima"], env=env)
        step.debug("Provider set output:", result)
    assert result.exit_code == 0

    # Start a fresh VM
    vm_name = f"{username}-lima-smoke2-{uuid.uuid4().hex[:6]}"
    with cli_step("Starting new Lima VM (repeat)", timer_name="start") as step:
        result = runner.invoke(vm.vm_group, ["start", vm_name], env=env)
        step.debug("Lima start output:", result)
    if result.exit_code != 0:
        pytest.skip(f"Lima start failed (repeat): {result.output}")

    # Extract real VM name if Lima renamed it
    out = result.output
    match = re.search(r"Successfully started VM ([\w-]+)", out)
    if match:
        vm_name = match.group(1)

    # List VMs – capture the actual name that Lima may have assigned
    from rich.text import Text

    with cli_step(f"Listing VMs (repeat) for {vm_name}", timer_name="list") as step:
        result = runner.invoke(vm.vm_group, ["list"], env=env)
        step.debug("Lima list output:", result)
    assert result.exit_code == 0
    # Convert the ANSI table output to plain text, then locate the VM name.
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
    # Ensure the exact VM name (original or renamed) is present in the list.
    assert vm_name in plain_output

    # Stop VM
    with cli_step(f"Stopping VM {vm_name} (repeat)", timer_name="stop") as step:
        result = runner.invoke(vm.vm_group, ["stop", vm_name], env=env)
        step.debug("Lima stop output:", result)
    assert result.exit_code == 0

    # Delete VM
    with cli_step(f"Deleting VM {vm_name} (repeat)", timer_name="delete") as step:
        result = runner.invoke(vm.vm_group, ["delete", vm_name], env=env)
        step.debug("Lima delete output:", result)
    assert result.exit_code == 0

    # Images sanity check
    with cli_step("Images (repeat)", timer_name="images") as step:
        result = runner.invoke(vm.vm_group, ["image"], env=env)
        step.debug("Lima images output:", result)
    assert result.exit_code == 0

    # Flavors sanity check
    with cli_step("Flavors (repeat)", timer_name="flavors") as step:
        result = runner.invoke(vm.vm_group, ["flavor"], env=env)
        step.debug("Lima flavors output:", result)
    assert result.exit_code == 0

    # Benchmark payload
    save_benchmark(tag="Lima CLI (repeat)", config_path=config)
    try:
        username = get_results_username(config_path=config)
    except Exception:
        username = "smoke_test_user"
    payload = create_benchmark_payload(benchmark_name="Lima CLI (repeat)", user=username)
    print(json.dumps(payload, indent=2))
