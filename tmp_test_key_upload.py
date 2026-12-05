"""Standalone script to manually test the ``vm key upload`` command.

This script reproduces the steps performed by the ``test-chameleon-cli`` smoke test
up to the SSH key upload stage. It uses the same ``setup_cli_config`` helper that
the test suite uses to generate a temporary ``clouds.yaml`` configuration file.

Running this script helps verify that the path normalisation logic added to
``src/cloudmesh/ai/command/vm/key/upload.py`` correctly resolves the public key
path (preventing the erroneous ``.pub.pub`` construction) without requiring any
network access to a real Chameleon endpoint.
"""

import os
import sys
from pathlib import Path

from click.testing import CliRunner

# Import the CLI entry point and the helper that creates a temporary config.
from cloudmesh.ai.command import vm
from tests.smoke.cli_helper import setup_cli_config


def main():
    # Create a temporary directory for the configuration files.
    tmp_dir = Path("/tmp/cloudmesh_smoke_test")
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # Provider configuration mirrors the fixture used in the smoke test.
    provider_config = {"key_path": "~/.ssh/id_rsa"}

    # Initialise a temporary ``clouds.yaml`` for the ``chameleon`` provider.
    _ = setup_cli_config(tmp_dir, "chameleon", provider_config)

    runner = CliRunner()

    # Set the default provider to ``chameleon``.
    result_set = runner.invoke(vm.vm_group, ["provider", "set", "chameleon"])
    print("Provider set exit code:", result_set.exit_code)
    print(result_set.output)

    # Construct the public key path as the test does (appending ``.pub``).
    pub_key_path = f"{provider_config['key_path']}.pub"
    print("Attempting key upload with path:", pub_key_path)

    result_upload = runner.invoke(
        vm.vm_group,
        ["key", "upload", pub_key_path, "--name", "smoke-key"],
    )
    print("Key upload exit code:", result_upload.exit_code)
    print(result_upload.output)

    # The expected behaviour in CI (where no SSH key exists) is a non‑zero exit
    # code with a clear error message about the missing public key.
    # The important part is that the path is ``.../id_rsa.pub`` (not ``.pub.pub``).


if __name__ == "__main__":
    sys.exit(main())
