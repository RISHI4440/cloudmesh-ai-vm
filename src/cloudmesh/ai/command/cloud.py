"""Top‑level ``cmx cloud <provider>`` command.

This command is a thin wrapper that forwards to the existing ``cmx vm cloud set``
implementation.  The real work is performed by ``cloudmesh.ai.command.vm.provider.set``
which updates the configuration file, synchronises the ``OS_CLOUD`` environment
variable, and prints a confirmation message.

The purpose of this wrapper is to provide a convenient shortcut for users who
prefer a shorter command (``cmx cloud multipass``) without having to type the
``vm`` sub‑group.
"""

import click

# ``handle_errors`` provides consistent error handling for all click commands.
from cloudmesh.ai.command._shared.exceptions import handle_errors


@click.command(name="cloud")
@click.argument("provider")
@click.pass_context
@handle_errors
def cloud_cmd(ctx: click.Context, provider: str):
    """Alias for ``cmx vm cloud set <provider>``.

    Invokes the existing provider‑set command so that all validation, config
    persistence, and environment handling remain in a single place.
    """
    # Import inside the function to avoid a circular import at module load time.
    from cloudmesh.ai.command.vm.provider.set import set_provider

    # ``ctx.invoke`` forwards the current click context (including any applicable
    # options such as ``--debug``) to the underlying command.
    ctx.invoke(set_provider, provider=provider)


# Export as ``cmd`` to match the convention used throughout the codebase.
cmd = cloud_cmd
