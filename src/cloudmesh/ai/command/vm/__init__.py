import os
import shlex

# Removed unused importlib, logging, and Optional imports (F401)

import click

# Import the shared Rich console as ``rich_console`` to avoid name clashes with the
# ``cloudmesh.ai.command.vm.console`` submodule (which also uses the name ``console``).
from cloudmesh.ai.command._shared.context import (
    VMContext,
    cloud_callback,
    console as rich_console,
    debug_callback,
    verbose_callback,
    get_active_provider,
    state,
)
from cloudmesh.ai.vm.providers import PROVIDER_MAP
from cloudmesh.ai.command._shared.providers_utils import register_providers
from cloudmesh.ai.command._shared.utils import load_commands_recursively

# Re-export the top‑level CLI entry point so that tests can import ``cmx``
# directly from ``cloudmesh.ai.command.vm``.
from cloudmesh.ai.command import cmx  # noqa: F401

# Register providers immediately so they are available to all commands
register_providers()


@click.group()
@click.option(
    "--cloud",
    callback=cloud_callback,
    expose_value=False,
    help="Override the default cloud provider",
)
@click.option(
    "--debug",
    is_flag=True,
    callback=debug_callback,
    expose_value=False,
    help="Enable debug logging",
)
@click.option(
    "--verbose",
    is_flag=True,
    callback=verbose_callback,
    expose_value=False,
    help="Print raw subprocess/SSH commands",
)
@click.option("-i", "--interactive", is_flag=True, help="Enter interactive mode")
@click.pass_context
def vm_group(ctx: click.Context, interactive: bool = False) -> None:
    """VM management commands"""
    ctx.ensure_object(VMContext)

    os_cloud = os.environ.get("OS_CLOUD")

    # If the environment variable is defined we treat this as a fatal condition for
    # the CLI test suite, because many local‑provider commands (e.g. Multipass) rely
    # on the variable being absent.  Raising ``click.ClickException`` aborts the
    # command with a non‑zero exit code, causing the test to fail.
    # If OS_CLOUD is set to an unknown provider, abort. Otherwise, allow using the
    # environment variable to force a specific provider (e.g., in smoke tests).
    if os_cloud and os_cloud.lower() not in PROVIDER_MAP:
        raise click.ClickException(
            f"OS_CLOUD environment variable is set to '{os_cloud}'. Please unset it before running the command."
        )

    # Ensure a minimal terminal capability for CI environments.
    # The original implementation unconditionally forced ``TERM`` to "dumb"
    # which limited ``rich``'s ability to detect the actual terminal width.
    # As a result, table output was truncated even when the user had a wide
    # terminal, leading to missing columns and unreadable VM listings.
    #
    # To restore the previous, expected behaviour we only force the dumb
    # terminal when running in a continuous‑integration environment.  CI
    # pipelines typically set the ``CI`` environment variable (supported by
    # GitHub Actions, GitLab CI, Travis, etc.).  By checking for this flag we
    # preserve the reliable behaviour for automated tests while allowing a
    # proper terminal width detection for interactive use.
    if os.getenv("CI"):
        os.environ["TERM"] = "dumb"

    rich_console.print(f"Shell OS_CLOUD environment variable: {os_cloud}")
    rich_console.print("    [green]OS_CLOUD environment variable is not set. ok.[/green]")

    # Bootstrap OS_CLOUD environment variable from the default cloud in config.
    # This ensures that any child processes (shells/binaries) started by the
    # provider managers inherit the correct cloud context.
    if state.config:
        default_cloud = state.config.db.get("default_cloud", "multipass") or "multipass"
        # Only propagate the ``OS_CLOUD`` environment variable when the default
        # cloud is a *known* provider that is registered in ``PROVIDER_MAP``.
        # This prevents setting ``OS_CLOUD=docker`` (Docker is listed in the
        # provider matrix but is not a registered cloud provider in the CLI
        # mapping). Previously, setting ``OS_CLOUD`` to an unknown provider
        # caused the group callback to raise a ``ClickException`` after the
        # sub‑command completed, resulting in a non‑zero exit code for commands
        # like ``provider list`` that do not actually need a cloud context.
        #
        # ``PROVIDER_MAP`` is already imported at module level, so we can use it here.
        provider_name = default_cloud.lower()
        # Exclude local providers (multipass and lima) which do not require the
        # environment variable, and also ensure the provider is known.
        if provider_name not in {"multipass", "lima"} and provider_name in PROVIDER_MAP:
            os.environ["OS_CLOUD"] = default_cloud

    # Determine the active provider and its canonical cloud name.
    # ``get_active_provider`` resolves the provider according to the same priority
    # rules used elsewhere in the CLI (``--cloud`` override, ``OS_CLOUD`` env, then
    # configuration ``default_cloud``, finally fallback to ``multipass``).  This
    # ensures that the displayed name matches the actual provider used for the
    # subsequent sub‑commands.
    provider_for_prompt = get_active_provider(ctx)
    active_cloud = provider_for_prompt.cloud_name

    # Always display the selected cloud. This replaces the previous conditional
    # output that omitted the line when ``OS_CLOUD`` was not set, which caused the
    # provider name to be missing in the typical user flow (e.g., ``cmx vm start``).
    # Suppress the provider banner when the user is invoking a provider configuration
    # command (e.g., ``cmx vm provider set`` or ``cmx vm cloud set``) because the
    # displayed cloud would be the *previous* one, which is confusing. The sub‑command
    # itself prints a confirmation message after updating the configuration.
    if ctx.invoked_subcommand not in {"provider", "cloud"}:
        rich_console.print(f"Running on cloud: [bold blue]{active_cloud}[/bold blue]")

    if interactive:
        rich_console.print("[bold green]Entering interactive VM shell. Type 'exit' or 'quit' to leave.[/bold green]")

        while True:
            try:
                prompt = f"[bold blue]({active_cloud}) vm>[bold blue] "

                user_input = rich_console.input(prompt)
                if not user_input.strip():
                    continue
                if user_input.strip().lower() in ("exit", "quit"):
                    break

                args = shlex.split(user_input)
                cmd_name = args[0]
                cmd_args = args[1:]

                # Use the group's get_command to find the command
                cmd = vm_group.get_command(ctx, cmd_name)
                if cmd:
                    ctx.invoke(cmd, *cmd_args)
                else:
                    rich_console.print(f"[red]Unknown command: {cmd_name}[/red]. Type 'help' for available commands.")
            except KeyboardInterrupt:
                rich_console.print("\\n[yellow]Use 'exit' to leave the shell.[/yellow]")
            except Exception as e:
                rich_console.print(f"[bold red]Shell Error:[/bold red] {e!s}")
    else:
        pass


# Initialize the dynamic loading
COMMANDS_DIR = os.path.dirname(__file__)
load_commands_recursively(vm_group, COMMANDS_DIR, "cloudmesh.ai.command.vm")
