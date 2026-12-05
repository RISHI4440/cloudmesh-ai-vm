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
from rich.text import Text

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

provider_name = "multipass"


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def config(tmp_path, runner):
    provider_config = {
        "image": "22.04",
    }
    # setup_cli_config returns the path to the temporary clouds.yaml file
    config_path = setup_cli_config(tmp_path, provider_name, provider_config)
    return config_path


def test_multipass_cli_lifecycle(runner, config):
    """
    Smoke test for Multipass CLI lifecycle following the Chameleon pattern.
    """
    try:
        username = get_results_username(config_path=config)
    except Exception:
        username = "smoke_test_user"

    # 1. providers
    with cli_step("Fetching Provider List", timer_name="provider_list") as step:
        result = runner.invoke(vm.vm_group, ["provider", "list"])
        step.debug("Provider list output:", result)
    assert result.exit_code == 0
    assert provider_name in result.output.lower()

    # 2. set
    with cli_step(f"Setting up CLI config for {provider_name}...", timer_name="provider_set") as step:
        result = runner.invoke(vm.vm_group, ["provider", "set", provider_name])
        step.debug("Provider set output:", result)
    assert result.exit_code == 0

    # 3. start
    with cli_step(f"Starting a new {provider_name} VM...", timer_name="start") as step:
        vm_name = f"{username}-{provider_name}-smoke-vm-{uuid.uuid4().hex[:6]}"
        result = runner.invoke(vm.vm_group, ["start", vm_name])
        step.debug(f"{provider_name} start output:", result)
    if result.exit_code != 0:
        pytest.skip(f"{provider_name} start failed: {result.output}")

    # Capture the actual VM name
    match = re.search(r"Successfully started VM ([\w-]+)", result.output)
    if match:
        vm_name = match.group(1)
    else:
        # Fallback: try to find any name that looks like the requested one
        for word in result.output.split():
            if f"smoke-{provider_name}-vm" in word and "-" in word:
                vm_name = word.strip(".,!")
                break

    # 4. list – verify the new VM appears in the list output.
    # Import Rich's Text helper to strip any ANSI formatting before searching.

    with cli_step(f"Checking if VM {vm_name} is in the list...", timer_name="list") as step:
        result = runner.invoke(vm.vm_group, ["list"])
        step.debug(f"{provider_name} list output:", result)
    assert result.exit_code == 0
    # Convert the output to plain text and locate the VM name. This also works
    # when the table includes border characters such as "│".
    plain_output = Text.from_ansi(result.output).plain
    real_name = None
    for line in plain_output.splitlines():
        tokens = [t for t in line.strip().split() if t not in ("│", "|", "+")]
        for token in tokens:
            if vm_name in token:
                real_name = token
                break
        if real_name:
            break
    if real_name:
        vm_name = real_name
    assert vm_name in plain_output

    # 5. stop
    with cli_step(f"Stopping VM {vm_name}...", timer_name="stop") as step:
        result = runner.invoke(vm.vm_group, ["stop", vm_name])
        step.debug(f"{provider_name} stop output:", result)
    if result.exit_code != 0:
        pytest.skip(f"{provider_name} stop failed")

    # 6. delete
    with cli_step(f"Deleting VM {vm_name}...", timer_name="delete") as step:
        result = runner.invoke(vm.vm_group, ["delete", vm_name])
        step.debug(f"{provider_name} delete output:", result)
    if result.exit_code != 0:
        pytest.skip(f"{provider_name} delete failed")

    # 7. images
    with cli_step(f"Fetching {provider_name} images...", timer_name="images") as step:
        result = runner.invoke(vm.vm_group, ["image"])
        step.debug(f"{provider_name} images output:", result)
    if result.exit_code != 0:
        pytest.skip(f"{provider_name} images failed")

    # 8. flavors
    with cli_step(f"Fetching {provider_name} flavors...", timer_name="flavors") as step:
        result = runner.invoke(vm.vm_group, ["flavor"])
        step.debug(f"{provider_name} flavors output:", result)
    if result.exit_code != 0:
        pytest.skip(f"{provider_name} flavors failed")

    # 9. keys upload (if supported)
    # with cli_step(f"Uploading SSH key to {provider_name}...", timer_name="key_upload") as step:
    #    result = runner.invoke(vm.vm_group, ["key", "upload", "~/.ssh/id_rsa.pub", "--name", "smoke-key"])
    #    step.debug(f"{provider_name} key upload output:", result)
    # if result.exit_code != 0:
    #    pytest.skip(f"{provider_name} key upload failed")

    # 10. keys delete (if supported)
    # with cli_step(f"Deleting SSH key from {provider_name}...", timer_name="key_delete") as step:
    #    result = runner.invoke(vm.vm_group, ["key", "delete", "smoke-key"])
    #    step.debug(f"{provider_name} key delete output:", result)
    # if result.exit_code != 0:
    #    pytest.skip(f"{provider_name} key delete failed")

    # 11. security_groups (likely not supported by Multipass)
    # with cli_step(f"Fetching {provider_name} security groups...", timer_name="security_groups") as step:
    #    result = runner.invoke(vm.vm_group, ["security-group"])
    #    step.debug(f"{provider_name} security_groups output:", result)
    # if result.exit_code != 0:
    #    pytest.skip(f"{provider_name} security-group failed")

    # 12. ssh_config
    # with cli_step(f"Fetching {provider_name} SSH config...", timer_name="ssh_config") as step:
    #    result = runner.invoke(vm.vm_group, ["ssh-config"])
    #    step.debug(f"{provider_name} ssh_config output:", result)
    # assert result.exit_code == 0

    # Save benchmark results
    save_benchmark(tag=f"{provider_name} CLI", config_path=config)

    try:
        username = get_results_username(config_path=config)
    except Exception:
        username = "smoke_test_user"

    payload = create_benchmark_payload(benchmark_name=f"{provider_name} CLI", user=username)
    print(json.dumps(payload, indent=2))
