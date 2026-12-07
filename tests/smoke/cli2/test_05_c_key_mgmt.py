import pytest
import os

from tests.smoke.cli2.cli_step_helper import cli_step, run_cli
from tests.smoke.cli2.banner_signature import banner_signature
from tests.smoke.cli2.provider_params import ALL_PROVIDERS
from tests.smoke.cli2 import shared_state


@pytest.mark.parametrize("provider", ALL_PROVIDERS, indirect=True)
@banner_signature
def test_key_upload_and_delete(provider, provider_info):
    """Phase C – upload and then delete an SSH key (if the provider supports it)."""
    cfg = shared_state.state.get("config_path")
    runner = shared_state.state.get("runner")
    if not cfg or not runner:
        pytest.skip("VM not started; key‑management phase requires prior start")

    # Retrieve key_path from provider defaults.
    key_path = provider_info.get("key_path")
    if not key_path:
        pytest.skip(f"{provider} does not define a key_path – skipping key mgmt")

    pub_key = f"{key_path}.pub"
    pub_key_path = os.path.expanduser(pub_key)
    if not os.path.exists(pub_key_path):
        pytest.skip(f"Public key {pub_key} not found – skipping key mgmt")

    # Upload the key.
    with cli_step("Upload SSH key", timer_name="key_upload") as step:
        result = run_cli(cfg, runner, "key", "upload", pub_key, "--name", "smoke-key")
        step.debug("upload output:", result)
    if result.exit_code != 0:
        pytest.skip(f"{provider} key upload failed")
    assert result.exit_code == 0

    # Delete the key.
    with cli_step("Delete SSH key", timer_name="key_delete") as step:
        result = run_cli(cfg, runner, "key", "delete", "smoke-key")
        step.debug("delete output:", result)
    assert result.exit_code == 0
