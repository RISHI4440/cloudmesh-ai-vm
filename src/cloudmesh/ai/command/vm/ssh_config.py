import click

from cloudmesh.ai.command._shared.context import (
    console,
    get_active_provider,
    vm_options,
)
from cloudmesh.ai.command._shared.exceptions import handle_errors


@click.command()
@click.argument("name", required=False)
@click.pass_context
@vm_options
@handle_errors
def ssh_config(ctx: click.Context, name=None, **kwargs):
    """
    Generate SSH configuration for the VM.
    """
    provider = get_active_provider(ctx)
    # Provider usually has a method to generate the config or we can format it
    config = None
    if hasattr(provider, "get_ssh_config"):
        config = provider.get_ssh_config(name) if name else provider.get_ssh_config()

    if not config or config.startswith("Error:"):
        raise click.ClickException(config or "Could not generate SSH config.")
    if config:
        console.print(config)
    else:
        console.print("Could not generate SSH config.")


cmd = ssh_config
