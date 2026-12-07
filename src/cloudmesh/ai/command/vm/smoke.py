"""Smoke test command for ``cmx vm``.

This command mirrors the behaviour of the historic ``bin/smoke.sh`` script but
is implemented entirely in Python.  It iterates over the supported cloud
providers (or a single provider if supplied) and runs a series of ``cmx vm``
sub‑commands:

```
cmx cloud <provider>
cmx vm list
cmx vm start
cmx vm run hostname
cmx vm delete
cmx vm list
```

The command uses the existing Click command functions directly via
``ctx.invoke`` to avoid spawning external processes, ensuring consistent error
handling and full testability.
"""

from __future__ import annotations

import click
import shlex

from cloudmesh.ai.common.io import banner
from cloudmesh.ai.command._shared.context import vm_options
from cloudmesh.ai.command._shared.exceptions import handle_errors

# Import the sub‑commands that make up the smoke‑test workflow.
from cloudmesh.ai.command.cloud import cloud_cmd
from cloudmesh.ai.command.vm.list import list_group as vm_list
from cloudmesh.ai.command.vm.start import start as vm_start
from cloudmesh.ai.command.vm.run import run as vm_run
from cloudmesh.ai.command.vm.ssh import ssh as vm_ssh
from cloudmesh.ai.command.vm.delete import delete as vm_delete

SMOKE_SCRIPT = """
cmx cloud {provider}
cmx vm list
cmx vm start
cmx vm list
cmx vm run hostname
cmx vm delete
cmx vm list
"""
INTERNAL_PROVIDERS = [
    "aws",
    "azure",
    "google",
    "oracle",
    "openstack",
    "jetstream",
    "chameleon",
    "multipass",
    "vbox",
    "lima",
    "wsl2",
]


def _execute_line(ctx: click.Context, line: str) -> None:
    """Parse a single command line from ``SMOKE_SCRIPT`` and invoke the
    corresponding Click command.

    The implementation is deliberately lightweight – it only supports the subset
    of commands used by the smoke test. Unsupported commands are ignored with a
    warning so that future extensions to the script do not cause a hard failure.
    """
    banner(line.strip())
    parts = shlex.split(line.strip())
    if not parts:
        return
    # The script always starts with ``cmx``.
    if parts[0] != "cmx":
        return
    if len(parts) < 2:
        return
    top = parts[1]
    args = parts[2:]

    if top == "cloud":
        if not args:
            raise click.ClickException("Missing provider name for cloud command")
        ctx.invoke(cloud_cmd, provider=args[0])
    elif top == "vm":
        if not args:
            raise click.ClickException("Missing vm sub‑command")
        sub = args[0]
        sub_args = args[1:]
        if sub == "list":
            ctx.invoke(vm_list)
        elif sub == "start":
            ctx.invoke(vm_start)
        elif sub == "run":
            # ``cmx vm run hostname`` – the hostname is the command to execute.
            command = sub_args[0] if sub_args else None
            ctx.invoke(vm_run, command=command)
        elif sub == "ssh":
            # ``--help`` is printed by invoking the help text directly.
            if "--help" in sub_args:
                click.echo(vm_ssh.get_help(ctx))
            else:
                ctx.invoke(vm_ssh)
        elif sub == "delete":
            ctx.invoke(vm_delete)
        else:
            click.echo(f"[yellow]Skipping unknown vm sub‑command: {sub}[/yellow]")
    else:
        click.echo(f"[yellow]Skipping unknown top‑level command: {top}[/yellow]")


@click.command()
@click.pass_context
@click.argument("provider", required=False)
@vm_options
@handle_errors
def smoke(
    ctx: click.Context,
    provider: str | None = None,
    cloud: str = None,
    debug: bool = False,
    verbose: bool = False,
) -> None:
    """Run the smoke test for a specific provider or for all providers.

    The test sequence is defined in ``SMOKE_SCRIPT`` and executed line‑by‑line
    using Click's ``invoke`` mechanism.
    """

    # Resolve the list of clouds to test.
    # The original implementation always iterated over all supported providers when
    # ``provider`` was omitted. This caused the command to attempt operations on
    # cloud providers (e.g., AWS) for which the user may not have any configuration
    # or credentials, leading to noisy errors in local environments.  The expected
    # behaviour for ``cmx vm smoke`` without an explicit provider is to run the
    # smoke test only for the *active* provider – i.e. the one that would be used
    # by other ``cmx vm`` commands (derived from ``--cloud`` flag, ``OS_CLOUD``
    # environment variable, or the ``default_cloud`` entry in the configuration).
    #
    # If a provider name is supplied we continue to honour it, validating that it
    # is a known internal provider.
    if provider:
        if provider not in INTERNAL_PROVIDERS:
            raise click.ClickException(
                f"Unknown cloud provider '{provider}'. Valid providers are: " f"{', '.join(INTERNAL_PROVIDERS)}"
            )
        clouds = [provider]
    else:
        # Determine the active provider based on the same precedence rules used by
        # the rest of the CLI (CLI override, OS_CLOUD, config default, fallback).
        # ``get_active_provider`` returns a provider instance, from which we take the
        # canonical cloud name.
        from cloudmesh.ai.command._shared.context import get_active_provider

        active_provider = get_active_provider(ctx)
        default_cloud_name = getattr(active_provider, "cloud_name", None)
        if not default_cloud_name:
            # Fallback to the historic default if for some reason the provider
            # instance does not expose ``cloud_name``.
            default_cloud_name = "multipass"
        clouds = [default_cloud_name]

    for cloud_name in clouds:
        click.echo(f"=== Smoke test for cloud: {cloud_name} ===")
        # Execute each line of the script with the provider placeholder replaced.
        for raw_line in SMOKE_SCRIPT.strip().splitlines():
            line = raw_line.format(provider=cloud_name)
            _execute_line(ctx, line)
        click.echo(f"=== Completed smoke test for {cloud_name} ===")


# Export the command object expected by ``load_commands_recursively``.
cmd = smoke
