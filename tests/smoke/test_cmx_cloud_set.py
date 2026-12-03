"""Smoke test for the 'cmx vm cloud set' command.

This test verifies that the default cloud can be updated via the CLI
and that the changes are correctly persisted to the configuration file.
"""

import os
import yaml
import pytest
from click.testing import CliRunner
from rich.text import Text

from cloudmesh.ai.command import vm
from cloudmesh.ai.command._shared.context import state
from cloudmesh.ai.vm.state_manager import StateManager

import os
os.environ["TERM"] = "dumb"

@pytest.fixture
def runner():
    """Provide a CliRunner instance for invoking the cmx CLI."""
    return CliRunner()

@pytest.fixture
def config(tmp_path, runner):
    """Create a temporary clouds.yaml with initial configuration."""
    # Start with a baseline config containing two providers
    initial_config = {
        "username": "smoke_test_user",
        "clouds": {
            "chameleon": {"image": "ubuntu", "flavor": "small"},
            "multipass": {"template": "ubuntu"},
        },
        "default_cloud": "multipass",
    }
    
    config_dir = tmp_path / ".config" / "cloudmesh"
    config_dir.mkdir(parents=True)
    config_file = config_dir / "clouds.yaml"
    
    with open(config_file, "w") as f:
        yaml.dump(initial_config, f)
        
    # Inject a new StateManager instance into the global state proxy
    state.set_manager(StateManager(str(config_file)))
    
    return str(config_file)

def test_vm_cloud_set(runner, config):
    """Test that 'cmx vm cloud set' updates the default cloud correctly."""
    env = {"CLOUDMESH_VM_CONFIG": config}
    
    # 1. Verify initial state
    with open(config, "r") as f:
        data = yaml.safe_load(f)
    assert data.get("default_cloud") == "multipass"
    
    # 2. Set cloud to chameleon
    result = runner.invoke(vm.vm_group, ["cloud", "set", "chameleon"], env=env)
    plain_output = Text.from_ansi(result.output).plain
    assert result.exit_code == 0
    assert "Default provider set to chameleon" in plain_output
    
    # 3. Verify file was updated
    with open(config, "r") as f:
        data = yaml.safe_load(f)
    assert data.get("default_cloud") == "chameleon"
    
    # 4. Set cloud back to multipass
    result = runner.invoke(vm.vm_group, ["cloud", "set", "multipass"], env=env)
    plain_output = Text.from_ansi(result.output).plain
    assert result.exit_code == 0
    assert "Default provider set to multipass" in plain_output
    
    # 5. Verify file was updated again
    with open(config, "r") as f:
        data = yaml.safe_load(f)
    assert data.get("default_cloud") == "multipass"
