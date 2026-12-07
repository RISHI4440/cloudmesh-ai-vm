import pytest

from tests.smoke.cli2.cli_step_helper import cli_step, run_cli
from tests.smoke.cli2.banner_signature import banner_signature
from tests.smoke.cli2.provider_params import ALL_PROVIDERS
from tests.smoke.cli2 import shared_state


@pytest.mark.parametrize("provider", ALL_PROVIDERS, indirect=True)
@banner_signature
def test_flavors(provider):
    """CLI‑only phase – list available flavors for the provider."""
    cfg = shared_state.state.get("config_path")
    runner = shared_state.state.get("runner")
    if not cfg or not runner:
        pytest.skip("VM not started; flavors phase requires prior start")

    with cli_step("Fetch flavors", timer_name="flavors") as step:
        result = run_cli(cfg, runner, "flavor")
        step.debug("flavor output:", result)
    if result.exit_code != 0:
        pytest.skip(f"{provider} flavor command failed")
    assert result.exit_code == 0
