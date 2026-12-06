import os
import re
import subprocess
import uuid
from pathlib import Path

import sys as _sys
import site as _site

import pytest

from cloudmesh.ai.vm.factory import factory
from cloudmesh.ai.vm.state_manager import StateManager

# ---------------------------------------------------------------------------
# Shared fixtures for the API‑style smoke tests (Phase A‑E).
# ---------------------------------------------------------------------------

# Import utilities from the unified lifecycle module. The relative import works
# because ``conftest.py`` lives in ``tests/smoke`` and ``lifecycle_unified.py`` is a
# sibling module.
from .lifecycle_unified import (
    ProviderTestConfig,
    PROVIDER_CONFIGS,
    create_temp_config,
    verify_connectivity_multipass_exec,
    verify_connectivity_ssh_execute,
    verify_connectivity_run_command,
)

# Benchmark helper provides functionality to persist timing information after the suite runs.
from tests.smoke.benchmark_helper import save_benchmark
from cloudmesh.ai.common.stopwatch import StopWatch


@pytest.fixture(scope="session", autouse=True)
def smoke_cleanup():
    """
    Session-level fixture to clean up all VMs starting with 'smoke-'
    across all registered providers after all smoke tests have run.
    """
    yield

    try:
        # Use the default StateManager config path if available
        default_config = os.path.expanduser("~/.config/cloudmesh/clouds.yaml")
        if os.path.exists(default_config):
            state = StateManager(default_config)
        else:
            # If the default config doesn't exist, we can't perform the global cleanup
            print("Default cloudmesh config not found. Skipping global smoke cleanup.")
            return
        config = state.config
    except Exception as e:
        print(f"Could not load default config for smoke cleanup: {e}")
        return

    # Iterate over all providers registered in the factory
    for p_name in list(factory._registry.keys()):
        try:
            # Create the provider instance using the default config
            provider = factory.create(p_name, config)

            # List all VMs for this provider
            vms = provider.list_instances()
            if not vms:
                continue

            # Filter and delete VMs starting with 'smoke-'
            for vm in vms:
                name = vm.get("name")
                if name and name.startswith("smoke-"):
                    print(f"Cleaning up smoke VM {name} on {p_name}...")
                    provider.delete(name)

        except Exception:
            # Ignore providers that are not configured or fail to initialize
            # We don't want to fail the test suite because a provider we don't use is missing
            pass


# ---------------------------------------------------------------------------
# Ensure that user site‑packages are on the import path.
# The test environment may run with ``PYTHONNOUSERSITE`` or otherwise omit the
# user site directory, causing optional dependencies like ``yamldb`` – which is
# installed in the user site directory – to be missing at import time. Adding the
# path explicitly makes the imports robust without affecting normal operation.
# ---------------------------------------------------------------------------
_user_site = _site.getusersitepackages()
if _user_site and _user_site not in _sys.path:
    _sys.path.append(_user_site)


@pytest.fixture(scope="session")
def ssh_key(tmp_path_factory: pytest.TempPathFactory):
    """Generate an RSA key pair and start a fresh ``ssh-agent`` for the session.

    The agent is terminated and the related environment variables are cleaned up
    after the test session finishes.
    """
    tmp_dir: Path = tmp_path_factory.mktemp("ssh-agent")
    priv_key = tmp_dir / "id_rsa"
    pub_key = tmp_dir / "id_rsa.pub"

    # Generate a key pair without a passphrase.
    subprocess.run(
        ["ssh-keygen", "-t", "rsa", "-b", "2048", "-f", str(priv_key), "-N", ""],
        check=True,
        capture_output=True,
        text=True,
    )

    # Start a new ssh‑agent and capture its environment variables.
    agent_res = subprocess.run(["ssh-agent", "-s"], capture_output=True, text=True, check=True)
    for line in agent_res.stdout.splitlines():
        if m := re.search(r"SSH_AUTH_SOCK=([^;]+)", line):
            os.environ["SSH_AUTH_SOCK"] = m.group(1)
        if m := re.search(r"SSH_AGENT_PID=([0-9]+)", line):
            os.environ["SSH_AGENT_PID"] = m.group(1)

    # Add the private key to the agent (no passphrase).
    subprocess.run(["ssh-add", str(priv_key)], check=True)

    try:
        yield str(priv_key), str(pub_key)
    finally:
        # Terminate the temporary ssh‑agent.
        subprocess.run(
            ["ssh-agent", "-k"],
            env={k: v for k, v in os.environ.items() if k.startswith("SSH_")},
            check=False,
        )


@pytest.fixture(
    scope="session",
    # NOTE:
    # Historically the fixture filtered out providers that did not have a
    # corresponding binary in $PATH (e.g. ``shutil.which("jetstream")``).  This
    # caused the Jetstream provider to be omitted from the parametrisation unless
    # a dummy executable was placed on the system.  For the purposes of the
    # smoke‑API tests the provider can be exercised purely via the OpenStack SDK;
    # a binary is not required.  Therefore we drop the explicit binary check and
    # only respect ``skip_condition`` (which still ensures that the OpenStack CLI
    # is present for Jetstream).
    params=[cfg for cfg in PROVIDER_CONFIGS if cfg.skip_condition is None or not cfg.skip_condition()],
    ids=lambda cfg: cfg.name,
)
def provider_cfg(request: pytest.FixtureRequest) -> ProviderTestConfig:
    """Yield a :class:`ProviderTestConfig` for the current parametrisation.

    Scoped to ``session`` so that ``provider_obj`` (which is also session scoped)
    can safely depend on it without a ``ScopeMismatch`` error.
    """
    return request.param
    return request.param


@pytest.fixture(scope="session")
def provider_obj(provider_cfg: ProviderTestConfig, tmp_path_factory: pytest.TempPathFactory):
    """Instantiate the provider under test using a temporary ``clouds.yaml``.

    The temporary configuration is created with ``create_temp_config`` which
    injects any required test‑specific values (e.g. a temporary public key).
    After the test suite for a given provider completes, a benchmark file
    similar to the one generated by the CLI tests is saved using ``save_benchmark``.
    """
    # ``create_temp_config`` writes the file under ``<tmp>/ .config/cloudmesh/clouds.yaml``.
    config_root = tmp_path_factory.mktemp("config")
    config_file = create_temp_config(config_root, provider_cfg)
    state = StateManager(str(config_file))

    # Ensure the provider class is registered for the factory.
    factory.register(provider_cfg.name, provider_cfg.provider_class)
    provider = factory.create(provider_cfg.name, state.config)
    # Ensure a clean stopwatch state before the provider's tests start.
    StopWatch.clear()

    # Yield the provider to the tests. After all tests that depend on this fixture
    # have run (i.e., at the end of the session for this provider), we persist the
    # benchmark file.
    yield provider

    # Persist benchmark results for the API lifecycle using a tag that reflects the
    # provider name and indicates the API test suite.
    try:
        tag = f"{provider_cfg.name}-api"
        save_benchmark(tag=tag, config_path=str(config_file))
    except Exception as e:
        # In CI environments we don't want a failure to abort the entire suite – just log.
        print(f"Failed to save benchmark for {provider_cfg.name} API tests: {e}")
    finally:
        # Clear the timers after persisting the benchmark for this provider to avoid
        # leaking timers into the next provider’s benchmark file.
        StopWatch.clear()


# ---------------------------------------------------------------------------
# Autouse fixture to time each API test individually.
# This creates a StopWatch timer named "<provider>_<test_name>" for every test
# located in the ``tests/smoke/api`` package. The timers are stopped after the
# test finishes, ensuring the benchmark output contains timing information for
# all API‑style smoke tests.
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _api_test_timer(request, provider_cfg):
    """Wrap each API test in a timer.

    The fixture is only activated for test functions whose file path contains
    ``/tests/smoke/api/`` – i.e., the modular API smoke tests. It starts a timer
    before the test runs and stops it afterward. The timer name includes the
    provider name to avoid collisions when multiple providers are exercised in
    the same session.
    """
    # Only apply to API tests (skip CLI tests which have their own timers).
    if "tests/smoke/api" not in str(request.node.fspath):
        yield
        return

    timer_name = f"{provider_cfg.name}_{request.node.originalname}"
    StopWatch.start(timer_name)
    yield
    StopWatch.stop(timer_name)


@pytest.fixture(scope="module")
def running_vm(provider_obj, provider_cfg: ProviderTestConfig, ssh_key):
    """Start a VM for the provider and yield ``(vm_name, pub_key, priv_key)``.

    The fixture starts the VM once per provider (module scope) and verifies the
    expected connectivity strategy before yielding.  Cleanup is performed in the
    dedicated ``test_e_cleanup`` phase, but we also attempt a best‑effort delete
    in ``finally`` to avoid orphaned VMs if earlier phases fail.
    """
    priv_key_path, pub_key_path = ssh_key
    vm_name = f"test-{provider_cfg.name}-{uuid.uuid4().hex[:6]}"

    # Remove any stale VM with the same name.
    try:
        provider_obj.delete(vm_name)
    except Exception:
        pass

    # Start the VM.
    provider_obj.start(name=vm_name)

    # Verify connectivity according to the configured strategy.
    strategy = provider_cfg.connectivity_strategy
    if strategy == "run_command":
        assert verify_connectivity_run_command(provider_obj, vm_name)
    elif strategy == "ssh_execute":
        assert verify_connectivity_ssh_execute(provider_obj, vm_name, priv_key_path)
    elif strategy == "multipass_exec":
        assert verify_connectivity_multipass_exec(provider_obj, vm_name)
    else:
        pytest.fail(f"Unknown connectivity strategy: {strategy}")

    try:
        yield vm_name, pub_key_path, priv_key_path
    finally:
        # Defensive cleanup – the dedicated cleanup phase will also delete.
        try:
            provider_obj.delete(vm_name)
        except Exception:
            pass
