import webbrowser
import click

from cloudmesh.ai.command._shared.context import vm_options, get_active_provider

URL_MAP = {
    "CHI@TACC": "https://chi.tacc.chameleoncloud.org",
    "CHI@UC": "https://chi.uc.chameleoncloud.org",
    "CHI@NU": "https://chi.nu.chameleoncloud.org",
    "CHI@NCAR": "https://chi.ncar.chameleoncloud.org",
    "KVM@TACC": "https://kvm.tacc.chameleoncloud.org",
    "CHI@NRP": "https://chi.nrp.chameleoncloud.org",
    "Jetstream": "https://js2.jetstream-cloud.org/",
}


@click.command()
@vm_options
@click.option(
    "--site",
    type=click.Choice(list(URL_MAP.keys()), case_sensitive=False),
    help="Specify the cloud site",
)
@click.pass_context
def cmd(
    ctx: click.Context,
    site: str = None,
    cloud: str = None,
    debug: bool = False,
    verbose: bool = False,
    **kwargs,
) -> None:
    """Open the Horizon dashboard for the active cloud provider."""
    # 1. Determine which site to use
    target_site = site

    if not target_site:
        # Resolve the active provider using the shared helper. This respects
        # CLI overrides, the OS_CLOUD environment variable, and the configured
        # default cloud.
        provider = get_active_provider(ctx)
        # Retrieve the provider’s cloud configuration dictionary.
        cloud_cfg = provider.get_cloud_config(provider.cloud_name)
        # Prefer an explicit ``site`` entry; fall back to the legacy
        # ``region_name`` key for backward compatibility. Both typically contain
        # values such as "KVM@TACC" or "CHI@TACC" that correspond directly to the
        # keys in ``URL_MAP``.
        target_site = cloud_cfg.get("site") or cloud_cfg.get("region_name")
        # Jetstream historically uses a static display name when not otherwise
        # configured.
        if provider.cloud_name == "jetstream" and not target_site:
            target_site = "Jetstream"

    # 2. Resolve the URL
    if target_site:
        # Match the input (potentially lowercased by click.Choice) to the keys in URL_MAP
        lookup_key = next((k for k in URL_MAP if k.lower() == target_site.lower()), None)
        if lookup_key:
            url = URL_MAP[lookup_key]
            click.echo(f"Opening Horizon for {lookup_key}...")
            webbrowser.open(url)
            return

    click.echo("Could not determine the target cloud site.")
    click.echo("Available sites:")
    for s in URL_MAP:
        click.echo(f"  - {s}")
    click.echo("\nUse 'cmx vm horizon --site <SITE>' to open a specific one.")
