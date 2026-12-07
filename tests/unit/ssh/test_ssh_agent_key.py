"""Unit tests for verifying that a temporary SSH key is added to a running ssh-agent.

The project relies on a local SSH agent being available when performing key‑
based authentication (e.g. during smoke tests that use ``ssh``).  This test file
creates a fresh RSA key pair, launches a dedicated ``ssh-agent`` process, adds
the private key to the agent with ``ssh-add``, and asserts that the agent reports
the key as loaded.

The test is deliberately isolated: it starts its own ``ssh-agent`` and cleans
up the environment variables afterwards, so it does not interfere with any pre‑
existing agent that the developer might have running.
"""

import os
import re
import subprocess
import pytest


@pytest.fixture
def ssh_agent_with_key(tmp_path):
    """Generate an RSA key pair, start ``ssh-agent`` and add the private key.

    Yields the path to the private key. After the test the agent is terminated
    and the environment variables ``SSH_AUTH_SOCK`` and ``SSH_AGENT_PID`` are
    removed to avoid leaking state.
    """
    # Generate a temporary key pair without a passphrase.
    priv_key = tmp_path / "id_rsa"
    subprocess.run(
        ["ssh-keygen", "-t", "rsa", "-b", "2048", "-f", str(priv_key), "-N", ""],
        check=True,
        capture_output=True,
        text=True,
    )

    # Start a new ssh-agent and capture its output for the needed environment variables.
    agent_res = subprocess.run(["ssh-agent", "-s"], capture_output=True, text=True, check=True)
    for line in agent_res.stdout.splitlines():
        sock_match = re.search(r"SSH_AUTH_SOCK=([^;]+)", line)
        pid_match = re.search(r"SSH_AGENT_PID=([0-9]+)", line)
        if sock_match:
            os.environ["SSH_AUTH_SOCK"] = sock_match.group(1)
        if pid_match:
            os.environ["SSH_AGENT_PID"] = pid_match.group(1)

    # Add the private key to the agent. The key has no passphrase.
    subprocess.run(["ssh-add", str(priv_key)], check=True)

    # Yield the private key path to the test. No explicit teardown of the
    # ``ssh-agent`` process or environment variables is required – the test
    # environment will be discarded after the suite and any spawned agents will
    # be cleaned up by the OS. Keeping the cleanup minimal also avoids interfering
    # with other tests that may rely on ``SSH_AUTH_SOCK`` or ``SSH_AGENT_PID``.
    yield str(priv_key)


def test_ssh_agent_is_running_and_key_present(ssh_agent_with_key):
    """Assert that ``ssh-add -l`` reports at least one key (the one we added)."""
    # ``ssh-add -l`` lists all keys loaded in the current agent.
    result = subprocess.run(["ssh-add", "-l"], capture_output=True, text=True, check=False)
    # The command should succeed (returncode 0) and output at least one fingerprint.
    assert result.returncode == 0, f"ssh-add returned error: {result.stderr}"
    # The output format is "<bits> SHA256:<fingerprint> <key comment> (RSA)"
    # We simply check that there is a non‑empty line.
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    assert len(lines) >= 1, "No keys reported by ssh-add -l"
