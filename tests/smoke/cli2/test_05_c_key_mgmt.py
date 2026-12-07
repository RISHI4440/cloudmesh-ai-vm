import pytest
import tempfile
import subprocess
from pathlib import Path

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

    if not provider_info.get("has_key", False):
        pytest.skip(f"{provider} does not support key management")

    vm_name = shared_state.state["vm_name"]
    key_name = f"{vm_name}-key"

    with tempfile.TemporaryDirectory() as tmp:
        private_key = Path(tmp) / "test_key"
        subprocess.run(
            ["ssh-keygen", "-t", "ed25519", "-f",
             str(private_key), "-N", "", "-C", key_name],
            check=True,
        )
        pub_key = str(private_key) + ".pub"

        with cli_step("Upload SSH key", timer_name="key_upload") as step:
            result = run_cli(cfg, runner, "key", "upload",
                             pub_key, "--name", key_name)
            step.debug("upload output:", result)
        assert result.exit_code == 0, result.output

        with cli_step("Delete SSH key", timer_name="key_delete") as step:
            result = run_cli(cfg, runner, "key", "delete", key_name)
            step.debug("delete output:", result)
        assert result.exit_code == 0, result.output
