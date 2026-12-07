import pytest

from tests.smoke.cli2.cli_step_helper import cli_step, run_cli
from tests.smoke.cli2.banner_signature import banner_signature
from tests.smoke.cli2.provider_params import ALL_PROVIDERS


@pytest.mark.parametrize("provider", ALL_PROVIDERS, indirect=True)
@banner_signature
def test_provider_list_and_set(provider, runner, cli_cfg):
    """Phase A – verify that the provider can be listed and selected via CLI."""
    # Provider list
    with cli_step(f"Listing providers ({provider})", timer_name="provider_list") as step:
        result = run_cli(cli_cfg, runner, "provider", "list")
        step.debug("list output:", result)
    assert result.exit_code == 0
    assert provider in result.output.lower()

    # Provider set
    with cli_step(f"Setting provider {provider}", timer_name="provider_set") as step:
        result = run_cli(cli_cfg, runner, "provider", "set", provider)
        step.debug("set output:", result)
    assert result.exit_code == 0
