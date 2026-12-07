import os
import uuid
import pytest
from pathlib import Path
from cloudmesh.ai.vm.factory import factory
from cloudmesh.ai.vm.state_manager import StateManager
from cloudmesh.ai.common.io import banner
from cloudmesh.ai.common.stopwatch import StopWatch

# ``ssh_key`` and ``provider_cfg`` fixtures are defined in the parent ``tests/smoke``
# conftest.py and are automatically available here.


@pytest.fixture(scope="session")
def simple_vm(provider_cfg, ssh_key, tmp_path_factory, request):
    """Session‑wide fixture that creates (or reuses) a deterministic VM and returns
    a :class:`SimpleVM` helper.
    """
    priv_key, pub_key = ssh_key

    # ---------------------------------------------------------------------
    # 1️⃣  Build a temporary clouds.yaml configuration for the provider.
    # ---------------------------------------------------------------------
    config_root = tmp_path_factory.mktemp("config")
    from ..lifecycle_unified import create_temp_config

    config_file = create_temp_config(config_root, provider_cfg)
    state = StateManager(str(config_file))

    # ---------------------------------------------------------------------
    # 2️⃣  Instantiate the provider.
    # ---------------------------------------------------------------------
    factory.register(provider_cfg.name, provider_cfg.provider_class)
    provider = factory.create(provider_cfg.name, state.config)

    # ---------------------------------------------------------------------
    # 3️⃣  Deterministic, *single* VM name – we reuse the same VM across the
    #     entire API‑2 test session (and across successive pytest runs) to avoid
    #     duplicate instances.
    # ---------------------------------------------------------------------
    # The naming convention mirrors the original ``running_vm`` fixture but is
    # prefixed with ``api2`` to keep it distinct from the generic smoke tests.
    # ``username`` is taken from the *global* clouds.yaml if present; otherwise we
    # fall back to the provider’s own configuration (or a generic "user").
    import yaml

    # Resolve the username for the VM name.  Prefer the per‑provider ``username``
    # entry in the global ``clouds.yaml``.  If absent, fall back to the temporary
    # provider configuration used for this test run.  If still missing, raise a
    # clear error instead of silently using a generic placeholder.
    global_cfg_path = os.path.expanduser("~/.config/cloudmesh/clouds.yaml")
    raw_username = None
    if os.path.exists(global_cfg_path):
        try:
            with open(global_cfg_path, "r", encoding="utf-8") as f:
                full_cfg = yaml.safe_load(f) or {}
            raw_username = full_cfg.get("clouds", {}).get(provider_cfg.name, {}).get("username")
            # If the provider-specific ``username`` is not present, fall back to a
            # top‑level ``username`` entry that applies globally.
            if not raw_username:
                raw_username = full_cfg.get("username")
        except Exception:
            raw_username = None
    if not raw_username:
        # Provider‑specific temporary config may contain a username (e.g., from a
        # default in the test fixtures).  Use it if available.
        temp_cfg = provider.get_cloud_config(provider_cfg.name) or {}
        raw_username = temp_cfg.get("username")
    if not raw_username:
        raise RuntimeError(
            f"Username not found for provider '{provider_cfg.name}'. "
            f"Add a `username:` entry in your global clouds.yaml ({global_cfg_path}) "
            f"or ensure the provider configuration includes a `username` field."
        )
    username = raw_username.replace("_", "-")

    # ---------------------------------------------------------------------
    # 3️⃣  Deterministic *and* unique VM name – include a short UUID component.
    # ---------------------------------------------------------------------
    # The original deterministic name omitted a UUID, which caused stale name
    # collisions when a previous test run deleted the VM.  To guarantee a fresh
    # unique name while still reusing the same VM within a single pytest session,
    # we persist the generated name in ``~/.cloudmesh/api2_vm_<provider>.txt``.
    # If the persisted VM still exists on the provider we reuse it; otherwise a
    # new name with a short UUID suffix is generated.
    test_file = Path(os.path.expanduser(f"~/.cloudmesh/api2_vm_{provider_cfg.name}.txt"))
    if test_file.is_file():
        # Load the previously generated name.
        vm_name = test_file.read_text().strip()
        # Verify the VM still exists – clouds may delete or recycle names.
        try:
            vm_exists = provider.exists(vm_name)
        except Exception:
            vm_exists = False
        if not vm_exists:
            # Generate a fresh name if the old one is gone.
            vm_name = f"api2-{username}-{provider_cfg.name}-{uuid.uuid4().hex[:6]}"
            test_file.write_text(vm_name)
    else:
        # No persisted name – create a new one immediately.
        vm_name = f"api2-{username}-{provider_cfg.name}-{uuid.uuid4().hex[:6]}"
        test_file.parent.mkdir(parents=True, exist_ok=True)
        test_file.write_text(vm_name)
        vm_exists = False

    # If the persisted name exists, ``vm_exists`` might be undefined; ensure it
    # is set for the later logic.
    try:
        vm_exists = provider.exists(vm_name)
    except Exception:
        vm_exists = False

    if vm_exists:
        banner(f"Reusing existing VM {vm_name}")
        # Ensure it is running – some providers require an explicit ``start``
        # for a stopped instance.
        try:
            provider.start(name=vm_name)
        except Exception:
            # ``start`` may raise if the VM is already running; ignore.
            pass
    else:
        banner(f"Creating VM {vm_name}")
        provider.start(name=vm_name)

    # ---------------------------------------------------------------------
    # 4️⃣  Wait until the VM reaches the provider‑specific running state.
    # ---------------------------------------------------------------------
    assert provider.wait_for_status(
        vm_name, provider_cfg.running_status, timeout=600
    ), f"{vm_name} never reached running status"

    # ---------------------------------------------------------------------
    # 5️⃣  Verify connectivity (mirrors the original smoke fixture).
    # ---------------------------------------------------------------------
    from ..lifecycle_unified import (
        verify_connectivity_multipass_exec,
        verify_connectivity_ssh_execute,
        verify_connectivity_run_command,
    )

    strategy = provider_cfg.connectivity_strategy
    if strategy == "run_command":
        assert verify_connectivity_run_command(provider, vm_name)
    elif strategy == "ssh_execute":
        assert verify_connectivity_ssh_execute(provider, vm_name, priv_key)
    elif strategy == "multipass_exec":
        assert verify_connectivity_multipass_exec(provider, vm_name)
    else:
        pytest.fail(f"Unknown connectivity strategy: {strategy}")

    # ---------------------------------------------------------------------
    # 6️⃣  Return the ``SimpleVM`` helper instance.
    # ---------------------------------------------------------------------
    from .simple_vm import SimpleVM

    yield SimpleVM(provider, provider_cfg, pub_key, priv_key, vm_name)

    # NOTE: The VM is deliberately **not** deleted here – Phase‑E test performs the cleanup.


# ---------------------------------------------------------------------
# Per‑test timer – mirrors the original smoke timer but applies to the api2 path.
# ---------------------------------------------------------------------
@pytest.fixture(autouse=True)
def _api2_test_timer(request, provider_cfg):
    if "tests/smoke/api2" not in str(request.node.fspath):
        yield
        return
    timer_name = f"{provider_cfg.name}_{request.node.originalname}"
    StopWatch.start(timer_name)
    yield
    StopWatch.stop(timer_name)


# ---------------------------------------------------------------------
# Fixture for provider‑only tests (Phase‑A) that does **not** create a VM.
# This is used by ``tests/smoke/api2/test_a_provider.py`` to avoid side‑effects
# and to keep the VM lifecycle tests (Phase‑B to Phase‑E) separate.
# ---------------------------------------------------------------------


@pytest.fixture(scope="session")
def simple_vm_no_start(provider_cfg, ssh_key, tmp_path_factory):
    """Return a :class:`SimpleVM` *without* starting a VM.

    The fixture mirrors the ``simple_vm`` implementation up to the point where a
    VM would be created. It provides a ``SimpleVM`` instance that can be used for
    provider‑metadata queries (e.g., images, flavors, security groups) without
    incurring the cost of provisioning a VM. Later tests that require a running
    VM continue to use the original ``simple_vm`` fixture.
    """
    priv_key, pub_key = ssh_key

    # ---------------------------------------------------------------------
    # 1️⃣ Build a temporary clouds.yaml configuration for the provider.
    # ---------------------------------------------------------------------
    config_root = tmp_path_factory.mktemp("config")
    from ..lifecycle_unified import create_temp_config

    config_file = create_temp_config(config_root, provider_cfg)
    state = StateManager(str(config_file))

    # ---------------------------------------------------------------------
    # 2️⃣ Instantiate the provider.
    # ---------------------------------------------------------------------
    factory.register(provider_cfg.name, provider_cfg.provider_class)
    provider = factory.create(provider_cfg.name, state.config)

    # ---------------------------------------------------------------------
    # 3️⃣ Determine a deterministic, unique VM name (same logic as ``simple_vm``).
    # ---------------------------------------------------------------------
    import yaml

    # Resolve the username for the VM name.  Prefer the per‑provider ``username``
    # entry in the global clouds.yaml.  If not present, fall back to the temporary
    # provider configuration used for the test run.  If still missing, raise an
    # explicit error – we no longer default to a generic "user".
    global_cfg_path = os.path.expanduser("~/.config/cloudmesh/clouds.yaml")
    raw_username = None
    if os.path.exists(global_cfg_path):
        try:
            with open(global_cfg_path, "r", encoding="utf-8") as f:
                full_cfg = yaml.safe_load(f) or {}
            raw_username = full_cfg.get("clouds", {}).get(provider_cfg.name, {}).get("username")
            # Fallback to a global username if the provider does not define one.
            if not raw_username:
                raw_username = full_cfg.get("username")
        except Exception:
            raw_username = None
    if not raw_username:
        temp_cfg = provider.get_cloud_config(provider_cfg.name) or {}
        raw_username = temp_cfg.get("username")
    if not raw_username:
        raise RuntimeError(
            f"Username not found for provider '{provider_cfg.name}'. "
            f"Add a `username:` entry in your global clouds.yaml ({global_cfg_path}) "
            f"or ensure the provider configuration includes a `username` field."
        )
    username = raw_username.replace("_", "-")

    from pathlib import Path
    import uuid

    test_file = Path(os.path.expanduser(f"~/.cloudmesh/api2_vm_{provider_cfg.name}.txt"))
    if test_file.is_file():
        vm_name = test_file.read_text().strip()
        # Verify the VM still exists – if not, generate a fresh name.
        try:
            vm_exists = provider.exists(vm_name)
        except Exception:
            vm_exists = False
        if not vm_exists:
            vm_name = f"api2-{username}-{provider_cfg.name}-{uuid.uuid4().hex[:6]}"
            test_file.write_text(vm_name)
    else:
        vm_name = f"api2-{username}-{provider_cfg.name}-{uuid.uuid4().hex[:6]}"
        test_file.parent.mkdir(parents=True, exist_ok=True)
        test_file.write_text(vm_name)
        vm_exists = False

    # ``simple_vm_no_start`` does not attempt to start or wait for the VM.
    # It simply returns the helper for provider‑metadata operations.
    from .simple_vm import SimpleVM

    return SimpleVM(provider, provider_cfg, pub_key, priv_key, vm_name)
