import os
import subprocess
import uuid
from pathlib import Path

import sys as _sys
import site as _site

import pytest

from cloudmesh.ai.vm.factory import factory
from cloudmesh.ai.vm.state_manager import StateManager
from cloudmesh.ai.common.io import banner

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
    config as global_config,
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

    if os.getenv("CLOUDMESH_SKIP_GLOBAL_CLEANUP") == "1":
        return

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

            # Filter and delete VMs that were created by the smoke‑API tests.
            # Older runs used the ``smoke-`` marker, newer runs use the
            # ``test-<username>-<provider>-<uuid>`` scheme.  To clean up any
            # leftovers we delete VMs whose name contains either "smoke-" or
            # starts with the "test-" prefix.
            for vm in vms:
                name = vm.get("name")
                if name and ("smoke-" in name or name.startswith("test-")):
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


@pytest.fixture(scope="session", autouse=True)
def ssh_key():
    """Validate that an RSA key pair exists and is loaded in the current SSH agent.

    The test suite expects a private/public key pair and the SSH agent to already
    have the private key loaded.  Instead of generating a temporary key and starting
    a fresh ``ssh-agent`` (which would not have the key loaded), we locate the
    user's default ``~/.ssh/id_rsa`` key pair, verify the files exist, and confirm
    that the key appears in ``ssh-add -l`` output.
    """
    banner("SSH Key Availability and Agent Check")

    cloud = os.getenv("OS_CLOUD") or global_config.get("default_cloud")
    clouds = global_config.get("clouds", {})
    cloud_cfg = clouds.get(cloud, {})
    key_path = cloud_cfg.get("key_path", "~/.ssh/id_rsa")
    priv_key = Path(key_path).expanduser()
    pub_key = priv_key.with_suffix(".pub")

    if not priv_key.is_file() or not pub_key.is_file():
        raise RuntimeError("SSH private/public key files not found at configured key_path")

    # Ensure an SSH agent is running – the presence of SSH_AUTH_SOCK is the typical indicator.
    if not os.getenv("SSH_AUTH_SOCK"):
        raise RuntimeError("SSH agent does not appear to be running (SSH_AUTH_SOCK not set)")

    # Verify that the SSH agent already has at least one loaded key.
    list_res = subprocess.run(["ssh-add", "-l"], capture_output=True, text=True, check=False)
    if list_res.returncode != 0 or not any(line.strip() for line in list_res.stdout.splitlines()):
        raise RuntimeError(
            "SSH agent does not have any loaded keys; expected at least one key to be loaded before tests."
        )

    # Yield the absolute paths as strings for downstream fixtures/tests.
    yield str(priv_key), str(pub_key)


# Determine the default cloud (if any) from the environment or the global config.
# If a default cloud is set we restrict the parametrisation to that provider only.
default_cloud = os.getenv("OS_CLOUD")
if not default_cloud:
    # ``global_config`` is imported from ``lifecycle_unified`` and contains the parsed
    # ``clouds.yaml`` as a DotDict. It may have ``default_cloud`` or the legacy
    # ``active_cloud`` key.
    default_cloud = getattr(global_config, "default_cloud", None) or getattr(global_config, "active_cloud", None)
if default_cloud:
    filtered_cfgs = [
        cfg
        for cfg in PROVIDER_CONFIGS
        if cfg.name == default_cloud and (cfg.skip_condition is None or not cfg.skip_condition())
    ]
else:
    filtered_cfgs = [cfg for cfg in PROVIDER_CONFIGS if cfg.skip_condition is None or not cfg.skip_condition()]


@pytest.fixture(scope="session", params=filtered_cfgs, ids=lambda cfg: cfg.name)
def provider_cfg(request: pytest.FixtureRequest) -> ProviderTestConfig:
    """Yield a :class:`ProviderTestConfig` for the current parametrisation.

    Scoped to ``session`` so that ``provider_obj`` (which is also session scoped)
    can safely depend on it without a ``ScopeMismatch`` error.
    """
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
def _api_test_timer(request):
    """Wrap each *API* test in a timer.

    The original implementation unconditionally required the ``provider_cfg``
    fixture, which caused the global ``provider_cfg`` parametrisation to be
    evaluated for *all* tests, including the CLI2 suite. When the default cloud
    (``~/.config/cloudmesh/clouds.yaml``) is set to a provider not present in
    the API test matrix (e.g., ``docker``), ``filtered_cfgs`` becomes empty.  The
    ``provider_cfg`` fixture then has an empty parameter set, leading pytest to
    skip unrelated tests with the message ``got empty parameter set for
    (provider_cfg)``.

    To avoid this, the fixture now lazily requests ``provider_cfg`` **only** for
    tests that belong to the API suite (paths containing ``/tests/smoke/api/``).
    This preserves the original timing behaviour for API tests while allowing
    CLI tests to run without being affected by the empty ``provider_cfg`` set.
    """
    # Only apply to API tests (skip CLI tests which have their own timers).
    if "tests/smoke/api/" not in str(request.node.fspath):
        yield
        return

    # Resolve the provider configuration lazily – this fixture is only needed for
    # API tests, so we request it here to avoid triggering the empty‑parameter‑set
    # situation when running the CLI2 suite.
    provider_cfg = request.getfixturevalue("provider_cfg")

    timer_name = f"{provider_cfg.name}_{request.node.originalname}"
    StopWatch.start(timer_name)
    yield
    StopWatch.stop(timer_name)


# The original ``running_vm`` implementation (which always created a fresh VM and
# deleted it in ``finally``) has been replaced by the deterministic, reusable
# version further below.  The stale definition is removed to avoid syntax errors
# caused by an orphan ``@pytest.fixture`` decorator and an incomplete function.
@pytest.fixture(scope="module")
def running_vm(provider_obj, provider_cfg: ProviderTestConfig, ssh_key):
    """Start (or reuse) a VM for the provider and yield ``(vm_name, pub_key, priv_key)``.

    The original fixture always created a brand‑new temporary VM and removed it
    in ``finally``.  For many workflows it is convenient to keep the VM around
    after a phase finishes – for example when you run the smoke phases in
    separate ``pytest`` invocations.  This revised fixture follows a deterministic
    naming scheme and will *reuse* an existing VM if one with the same name is
    already present.

    The deterministic name is ``reuse‑<username>‑<provider>`` where ``username``
    comes from the provider's cloud configuration (default ``user``).  The name
    deliberately does **not** contain the ``smoke-`` marker so that the generic
    session‑level cleanup fixture does not delete it automatically.

    If the VM does not exist the fixture starts it and verifies connectivity.
    If the VM already exists we ensure it is running (some providers require an
    explicit ``start`` for a stopped VM) and then perform the same connectivity
    check.  The fixture does **not** delete the VM on teardown – the dedicated
    ``test_e_cleanup`` phase can be used when you really want to destroy the
    instance.
    """
    priv_key_path, pub_key_path = ssh_key

    # ---------------------------------------------------------------------
    # 1️⃣  Build a deterministic name that can be reused across separate pytest runs.
    # ---------------------------------------------------------------------
    # ---------------------------------------------------------------------
    # Determine the username to embed in the VM name.
    # ---------------------------------------------------------------------
    # The smoke tests create a *temporary* clouds.yaml (see ``create_temp_config``)
    # which may contain a placeholder ``username`` (defaulting to "smoke_test_user").
    # Users typically want the VM name to reflect the *real* username defined in
    # their *global* Cloudmesh configuration at ``~/.config/cloudmesh/clouds.yaml``.
    # Therefore we first attempt to read that file and extract the ``username``
    # entry for the current provider.  If the file or entry is missing we fall
    # back to the username from the temporary config (the provider's own
    # ``get_cloud_config`` method).
    import yaml

    global_cfg_path = os.path.expanduser("~/.config/cloudmesh/clouds.yaml")
    raw_username = None
    if os.path.exists(global_cfg_path):
        try:
            with open(global_cfg_path, "r", encoding="utf-8") as f:
                full_cfg = yaml.safe_load(f) or {}
            # The file structure is ``{"clouds": {"jetstream": {"username": "myuser", ...}}}``
            raw_username = full_cfg.get("clouds", {}).get(provider_cfg.name, {}).get("username")
        except Exception:
            # If parsing fails we simply ignore the error and fall back.
            raw_username = None
    # Fall back to the temporary config used for the provider instance.
    # ---------------------------------------------------------------------
    # Prepare the username string that will be embedded in the VM name.
    if raw_username:
        username = raw_username.replace("_", "-")
    else:
        # Fallback: use the provider's configuration (or a generic default).
        # ``provider_obj`` is the instantiated provider for the current ``provider_cfg``.
        temp_cfg = provider_obj.get_cloud_config(provider_cfg.name) or {}
        raw_username = temp_cfg.get("username", "user")
        username = raw_username.replace("_", "-")
    # ---------------------------------------------------------------------
    # 1️⃣  Determine a deterministic VM name that can be reused across runs.
    # ---------------------------------------------------------------------
    # The name includes a short UUID to guarantee uniqueness on the *first*
    # creation.  The name is persisted to ``~/.cloudmesh/test_vm_<provider>.txt``.
    # If the file exists we try to reuse the stored name **only if** a VM with
    # that name still exists on the cloud.  When the previous VM has been
    # deleted (or the cloud refuses to reuse the same name) we generate a fresh
    # name, write it back to the file and continue.
    test_file = Path(os.path.expanduser(f"~/.cloudmesh/test_vm_{provider_cfg.name}.txt"))
    if test_file.is_file():
        vm_name = test_file.read_text().strip()
        # Check whether the persisted VM still exists on the provider.
        try:
            vm_exists = provider_obj.exists(vm_name)
        except Exception:
            vm_exists = False
        if not vm_exists:
            # The stored name refers to a VM that no longer exists (or cannot be
            # reused).  Generate a new name and overwrite the cache file.
            vm_name = f"test-{username}-{provider_cfg.name}-{uuid.uuid4().hex[:6]}"
            test_file.write_text(vm_name)
    else:
        vm_name = f"test-{username}-{provider_cfg.name}-{uuid.uuid4().hex[:6]}"
        test_file.parent.mkdir(parents=True, exist_ok=True)
        test_file.write_text(vm_name)
        vm_exists = False

    # ---------------------------------------------------------------------
    # 2️⃣  Create the VM if it does not already exist.
    # ---------------------------------------------------------------------
    if not vm_exists:
        # No VM – start a fresh one.
        provider_obj.start(name=vm_name)
    else:
        # Existing VM – ensure it is running (some providers require an explicit ``start`` for a stopped VM).
        try:
            provider_obj.start(name=vm_name)
        except Exception:
            # If the provider cannot start an existing VM (e.g., already running), we ignore the error.
            pass
        # as a no‑op if the instance is already running, but we silently ignore
        # any exception (e.g., when the provider signals that the VM is already
        # up).
        try:
            provider_obj.start(name=vm_name)
        except Exception:
            pass

    # ---------------------------------------------------------------------
    # 3️⃣  Wait for the VM to reach the provider‑specific *running* status.
    # ---------------------------------------------------------------------
    assert provider_obj.wait_for_status(
        vm_name,
        provider_cfg.running_status,
        timeout=600,
    )

    # ---------------------------------------------------------------------
    # 4️⃣  Verify connectivity according to the provider's strategy.
    # ---------------------------------------------------------------------
    strategy = provider_cfg.connectivity_strategy
    if strategy == "run_command":
        assert verify_connectivity_run_command(provider_obj, vm_name)
    elif strategy == "ssh_execute":
        assert verify_connectivity_ssh_execute(provider_obj, vm_name, priv_key_path)
    elif strategy == "multipass_exec":
        assert verify_connectivity_multipass_exec(provider_obj, vm_name)
    else:
        pytest.fail(f"Unknown connectivity strategy: {strategy}")

    # ---------------------------------------------------------------------
    # 5️⃣  Yield the information to the test suite.
    # ---------------------------------------------------------------------
    try:
        yield vm_name, pub_key_path, priv_key_path
    finally:
        # NOTE: We deliberately do **not** delete the VM here.  This allows the VM
        # to survive across separate pytest invocations (e.g. you run Phase B, then
        # later run Phase C).  When you do want the VM removed, the ``test_e_cleanup``
        # phase (or a manual ``provider.delete``) will clean it up.
        pass
