import shlex
from pathlib import Path

from unittest.mock import MagicMock, patch

import pytest

from cloudmesh.ai.vm.local.LimaManager import Provider


@pytest.fixture
def mock_config():
    return {"clouds": {"lima": {"template": "ubuntu"}}}


@pytest.fixture
def provider(mock_config):
    """Provider fixture with _run_command mocked for key management tests."""
    with patch.object(Provider, "_run_command") as mock_run:
        # Mock initialization verification of limactl binary.
        mock_run.return_value = MagicMock(returncode=0, stdout="")
        prov = Provider(mock_config)
        mock_run.reset_mock()
        prov._run_command = mock_run
        yield prov


def test_upload_key_escaping(provider, tmp_path):
    # Create a dummy public key file with a single quote in its content.
    key_content = "ssh-rsa AAAAB3Nza... 'quote' ... user@host"
    key_file: Path = tmp_path / "id_rsa.pub"
    key_file.write_text(key_content)

    key_name = "my'key'name"
    vm_name = "test-vm"

    assert provider.upload_key(str(key_file), key_name, vm_name) is True

    combined = f"{key_content} # {key_name}"
    escaped_entry = shlex.quote(combined)

    # Verify the command was invoked with the expected limactl wrapper and that the
    # remote command includes both the `printf` invocation and the correctly escaped
    # key entry. This approach avoids brittle string‑matching on the exact quoting of
    # the newline escape sequence.
    called_args = provider._run_command.call_args[0][0]
    assert called_args[:6] == ["limactl", "shell", vm_name, "--", "sh", "-c"]
    remote_cmd = called_args[6]
    assert "printf" in remote_cmd
    assert escaped_entry in remote_cmd


def test_delete_key_escaping(provider):
    key_name = "my/key'name"
    vm_name = "test-vm"

    assert provider.delete_key(key_name, vm_name) is True

    called_args = provider._run_command.call_args[0][0]
    assert called_args[:6] == ["limactl", "shell", vm_name, "--", "sh", "-c"]
    remote_cmd = called_args[6]
    # The remote command should contain the grep pattern with the key name.
    assert f"grep -vF '# {key_name}'" in remote_cmd


def test_upload_key_missing_file(provider, tmp_path):
    missing_path = tmp_path / "nonexistent.pub"
    vm_name = "test-vm"
    # Should gracefully return False without invoking _run_command.
    assert provider.upload_key(str(missing_path), "key", vm_name) is False
    provider._run_command.assert_not_called()


def test_upload_key_missing_vm_name(provider, tmp_path):
    key_file = tmp_path / "id_rsa.pub"
    key_file.write_text("ssh-rsa AAAAB3Nza...")
    # No vm_name supplied should result in False and no command execution.
    assert provider.upload_key(str(key_file), "key", vm_name=None) is False
    provider._run_command.assert_not_called()


def test_delete_key_missing_vm_name(provider):
    # Missing vm_name should return False without executing any command.
    assert provider.delete_key("some-key", vm_name=None) is False
    provider._run_command.assert_not_called()
