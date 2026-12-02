"""Additional unit tests for the Multipass provider.

These tests focus on functionality that is **not** covered by the existing
Multipass test suite, namely:

* ``get_images`` – parsing of the ``multipass find`` JSON output.
* ``check_requirements`` – verification that the ``multipass`` binary exists on
  the host.
* ``wait_for_status`` – polling logic that waits until a VM reaches a target
  status or times out.
* ``info`` error handling – raising ``VMResourceError`` when the requested VM
  does not exist.

All tests use ``unittest.mock.MagicMock`` to stub out the heavy ``_run_command``
method, ensuring that no real Multipass commands are executed during the test
run.
"""

from __future__ import annotations

import json
import time
from unittest.mock import MagicMock

import pytest

from cloudmesh.ai.vm.local.MultipassManager import Provider
from cloudmesh.ai.vm.exceptions import VMResourceError


@pytest.fixture
def mock_config():
    """Return a minimal configuration dict for Multipass.

    The configuration mirrors the structure used throughout the existing test
    suite – only the fields required by the provider are included.
    """
    return {
        "clouds": {
            "multipass": {
                "image": "22.04",
                "cpus": 2,
                "memory": "4GiB",
                "disk": "20GiB",
            }
        }
    }


@pytest.fixture
def provider(mock_config):
    """Create a :class:`MultipassManager.Provider` with a mocked ``_run_command``.

    The ``_run_command`` attribute is replaced with a ``MagicMock`` in each test
    to avoid invoking the real ``multipass`` binary.
    """
    p = Provider(mock_config)
    p._run_command = MagicMock()
    return p


def test_get_images_parses_json(provider):
    """``get_images`` should return a list of parsed image dictionaries.

    The provider invokes ``multipass find --format json``. We mock the command
    output to contain a simple JSON structure and verify that the method extracts
    the expected fields.
    """
    raw_json = {
        "images": {
            "ubuntu": {
                "aliases": ["ubuntu"],
                "os": "Ubuntu",
                "release": "22.04",
                "version": "1"
            },
            "debian": {
                "aliases": [],
                "os": "Debian",
                "release": "11",
                "version": "1"
            },
        }
    }
    provider._run_command.return_value = MagicMock(
        stdout=json.dumps(raw_json), returncode=0
    )
    images = provider.get_images()
    # Two images should be returned.
    assert isinstance(images, list)
    assert len(images) == 2
    # Verify that required keys are present for each entry.
    for img in images:
        assert "name" in img
        assert "aliases" in img
        assert "os" in img
        assert "release" in img
        assert "version" in img
    # Spot‑check content for a known entry.
    ubuntu_entry = next(i for i in images if i["name"] == "ubuntu")
    assert ubuntu_entry["os"] == "Ubuntu"
    assert ubuntu_entry["release"] == "22.04"
    assert ubuntu_entry["aliases"] == ["ubuntu"]


def test_check_requirements_true(monkeypatch, provider):
    """When ``shutil.which`` finds the binary, ``check_requirements`` returns ``True``."""
    monkeypatch.setattr("shutil.which", lambda cmd: "/usr/bin/multipass")
    assert provider.check_requirements() is True


def test_check_requirements_false(monkeypatch, provider):
    """When ``shutil.which`` does **not** find the binary, ``check_requirements`` returns ``False``."""
    monkeypatch.setattr("shutil.which", lambda cmd: None)
    assert provider.check_requirements() is False


def test_wait_for_status_success(monkeypatch, provider):
    """``wait_for_status`` should return ``True`` once the VM reaches the target status.

    The test simulates two polling cycles: the first reports a non‑matching
    status, the second reports the target status. ``time.sleep`` is patched to a
    no‑op to keep the test fast.
    """
    # ``list`` first returns a VM that is stopped, then running.
    provider.list = MagicMock(
        side_effect=[
            [{"name": "test-vm", "status": "Stopped"}],
            [{"name": "test-vm", "status": "Running"}],
        ]
    )

    # Simulate time progressing by 1 s on each call.
    time_counter = {"value": 0.0}

    def fake_time():
        current = time_counter["value"]
        time_counter["value"] += 1.0
        return current

    monkeypatch.setattr(time, "time", fake_time, raising=False)
    monkeypatch.setattr(time, "sleep", lambda _: None, raising=False)

    # Use a small timeout – the function should return before the timeout.
    result = provider.wait_for_status(name="test-vm", target_status="running", timeout=5)
    assert result is True
    # ``list`` should have been called at least twice.
    assert provider.list.call_count >= 2


def test_wait_for_status_timeout(monkeypatch, provider):
    """If the VM never reaches the target status, ``wait_for_status`` returns ``False``.

    The mock ``list`` always returns a VM in a non‑target state. ``time.time`` is
    advanced on each call to ensure the loop exits after the given timeout.
    """
    provider.list = MagicMock(
        return_value=[{"name": "test-vm", "status": "Stopped"}]
    )

    # Increment the fake clock by 1 second per call.
    time_counter = {"value": 0.0}

    def fake_time():
        current = time_counter["value"]
        time_counter["value"] += 1.0
        return current

    monkeypatch.setattr(time, "time", fake_time, raising=False)
    monkeypatch.setattr(time, "sleep", lambda _: None, raising=False)

    # Timeout set to 3 seconds – with our fake clock this means the loop will
    # iterate twice before the condition fails.
    result = provider.wait_for_status(name="test-vm", target_status="running", timeout=3)
    assert result is False
    # ``list`` should have been called at least twice.
    assert provider.list.call_count >= 2


def test_info_raises_when_vm_not_found(provider):
    """Calling ``info`` on a non‑existent VM should raise ``VMResourceError``.

    The provider's ``exists`` method is monkey‑patched to return ``False``.
    """
    provider.exists = MagicMock(return_value=False)
    with pytest.raises(VMResourceError):
        provider.info(name="nonexistent")