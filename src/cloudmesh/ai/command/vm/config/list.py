import click

from cloudmesh.ai.command._shared.context import state
from cloudmesh.ai.command._shared.exceptions import handle_errors
from cloudmesh.ai.command._shared.ui import render_table


@click.command()
@handle_errors
def list_config(ctx: click.Context):
    """List all VM configuration settings."""
    config = state.config.to_dict()
    render_table("VM Configuration", ["Key", "Value"], [[k, v] for k, v in config.items()])


cmd = list_config
