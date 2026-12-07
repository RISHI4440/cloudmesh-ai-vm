from tests.smoke.benchmark_helper import save_benchmark


def test_benchmark_output(provider_cfg):
    save_benchmark(
        tag=f"{provider_cfg.name}-api2",
        config_path="",
    )
