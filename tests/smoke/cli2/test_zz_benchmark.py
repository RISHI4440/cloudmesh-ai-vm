import pytest
from tests.smoke.benchmark_helper import save_benchmark
from tests.smoke.cli2.provider_params import ALL_PROVIDERS


@pytest.mark.parametrize("provider", ALL_PROVIDERS, indirect=True)
def test_benchmark_output(provider, cli_cfg):
    """Final phase – write benchmark payload after all other phases."""
    # The tag includes the provider name for clarity.
    save_benchmark(tag=f"{provider}-cli2", config_path=cli_cfg)
