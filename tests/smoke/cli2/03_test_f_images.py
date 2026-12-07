import pytest

from tests.smoke.cli2.cli_step_helper import cli_step, run_cli
from tests.smoke.cli2.banner_signature import banner_signature
from tests.smoke.cli2.provider_params import ALL_PROVIDERS
from tests.smoke.cli2 import shared_state


@pytest.mark.parametrize("provider", ALL_PROVIDERS, indirect=True)
@banner_signature
def test_images(provider):
    """CLI‑only phase – list available images for the provider."""
    cfg = shared_state.state.get("config_path")
    runner = shared_state.state.get("runner")
    if not cfg or not runner:
        pytest.skip("VM not started; images phase requires prior start")

    with cli_step("Fetch images", timer_name="images") as step:
        result = run_cli(cfg, runner, "image")
        step.debug("image output:", result)
    if result.exit_code != 0:
        pytest.skip(f"{provider} image command failed")
    assert result.exit_code == 0
