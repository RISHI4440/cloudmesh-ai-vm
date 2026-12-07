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
@click.argument("provider", required=False)
@click.pass_context
@handle_errors
def cloud_cmd(ctx: click.Context, provider: str | None = None):
    """Top‑level ``cmx cloud`` command.

    This command serves two purposes:

    1. **Set the default provider** – When a *provider* argument is supplied the
       command delegates to ``cmx vm provider set <provider>`` (implemented in
       ``cloudmesh.ai.command.vm.provider.set``). This maintains a single source
       of truth for configuration updates and environment handling.
    2. **Show the current provider** – When called without any arguments it
       prints the name of the active provider. The active provider is resolved
       using the same precedence rules as the rest of the CLI (``--cloud``
       override, ``OS_CLOUD`` environment variable, ``default_cloud`` configuration
       entry, fallback to ``multipass``). This mirrors the behaviour of many CLI
       tools where invoking a configuration command without parameters displays the
       current setting.
    """

    if provider:
        # Import inside the function to avoid a circular import at module load time.
        from cloudmesh.ai.command.vm.provider.set import set_provider

        # ``ctx.invoke`` forwards the current click context (including any applicable
        # options such as ``--debug``) to the underlying command.
        ctx.invoke(set_provider, provider=provider)
    else:
        # No provider supplied – report the currently active one.
        # ``get_active_provider`` determines the provider based on the standard
        # precedence (CLI override, OS_CLOUD env var, config default, fallback).
        from cloudmesh.ai.command._shared.context import get_active_provider

        active = get_active_provider(ctx)
        # ``click.echo`` writes to stdout, matching the behavior of other commands.
        click.echo(active.cloud_name)


# Export as ``cmd`` to match the convention used throughout the codebase.
cmd = cloud_cmd
