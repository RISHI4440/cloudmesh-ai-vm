"""Test the new top‑level ``cmx cloud <provider>`` command.

The command should behave identically to ``cmx vm cloud set <provider>`` by
delegating to the existing provider‑set implementation.  This test verifies that
the command runs without error and prints the expected confirmation message.
"""

import os
import yaml
import pathlib

from click.testing import CliRunner

from cloudmesh.ai.command import cmx


def test_top_level_cloud_command(tmp_path: pathlib.Path):
    # Create a minimal configuration file that the StateManager expects.
    config_dir = tmp_path / ".config" / "cloudmesh"
    config_dir.mkdir(parents=True)
    config_path = config_dir / "clouds.yaml"
    config_path.write_text(
        yaml.safe_dump(
            {
                "clouds": {
                    "multipass": {
                        "image": "ubuntu",
                        "username": "test_user",
                    }
                },
                "default_cloud": "multipass",
                "username": "test_user",
            }
        )
    )

    # Point the CLI to the temporary config file.
    os.environ["CLOUDMESH_VM_CONFIG"] = str(config_path)
    # Ensure OS_CLOUD is unset to avoid interference.
    os.environ.pop("OS_CLOUD", None)

    runner = CliRunner()
    # Invoke the new top‑level command.
    result = runner.invoke(cmx, ["cloud", "multipass"])

    # The command should exit cleanly.
    assert result.exit_code == 0, f"CLI exited with {result.exit_code}: {result.output}"
    # The output from the underlying ``set_provider`` command includes this line.
    assert "Default provider set to multipass" in result.output
