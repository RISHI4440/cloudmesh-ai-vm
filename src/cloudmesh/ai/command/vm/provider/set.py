import click

from cloudmesh.ai.command._shared.context import console, state
from cloudmesh.ai.command._shared.exceptions import handle_errors


@click.command(name="set")
@click.pass_context
@click.argument("provider")
@handle_errors
def set_provider(ctx: click.Context, provider: str):
    """Set the default cloud provider."""
    # Update the configuration file (the underlying YamlDB writes immediately).
    state.db.set("default_cloud", provider)
    # ``state.save`` is a no‑op for backward compatibility; the DB changes are already persisted.
    state.save()

    # Keep the ``OS_CLOUD`` environment variable in sync for the current process. The
    # ``vm_group`` bootstrap logic sets ``OS_CLOUD`` for most providers but intentionally
    # skips ``multipass`` and ``lima`` because they are local. When the user switches to
    # one of those providers we must *remove* the variable to avoid stale values.
    import os

    normalized = provider.lower()
    if normalized in {"multipass", "lima"}:
        os.environ.pop("OS_CLOUD", None)
    else:
        os.environ["OS_CLOUD"] = provider

    console.print(f"Default provider set to [bold green]{provider}[/bold green].")


cmd = set_provider
