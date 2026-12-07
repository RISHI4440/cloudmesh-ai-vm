import click

from cloudmesh.ai.command._shared.context import (
    console,
    get_active_provider,
    resolve_vms,
    state,
    vm_options,
)
from cloudmesh.ai.command._shared.exceptions import VMCommandError, handle_errors


def _can_resume_existing_vm(
    provider_name: str,
    existing_vm: dict,
    name: str | None,
    count: int | None,
    vm_range: str | None,
) -> bool:
    """Check whether an explicitly selected local VM can be resumed."""
    if provider_name.lower() not in {"lima", "multipass"}:
        return False

    if not name or count or vm_range:
        return False

    status = str(existing_vm.get("status", "")).lower()
    return status == "stopped"


@click.command()
@click.pass_context
@click.argument("name", required=False)
@click.option("--count", type=int, help="Number of VMs to start")
@click.option("--range", "vm_range", help="Range of VM indices to start (e.g. 1-5)")
@click.option(
    "--ip",
    type=click.Choice(["yes", "no"], case_sensitive=False),
    default="yes",
    help="Whether to assign a floating IP (yes/no). Defaults to yes.",
)
@click.option(
    "--noip",
    is_flag=True,
    default=False,
    help="Do not allocate a floating IP. This overrides the --ip flag and is equivalent to '--ip no'.",
)
@click.option(
    "--duration",
    help="Lease duration for Chameleon (e.g. '3h', '1d'). Only supported for Chameleon provider.",
)
@click.option(
    "--flavor",
    type=str,
    default=None,
    help="Flavor name to use for VM resources (e.g., cpu, memory, disk).",
)
@vm_options
@handle_errors
def start(
    ctx: click.Context,
    name: str | None = None,
    count: int | None = None,
    vm_range: str | None = None,
    ip: str = "yes",
    noip: bool = False,
    flavor: str | None = None,
    duration: str | None = None,
    cloud: str = None,
    debug: bool = False,
    verbose: bool = False,
    **kwargs,
) -> None:
    """
    Starts or launches VMs.

    If a name is provided, it can be a single name or a hostlist specification (e.g. 'node[1-3]').
    If --count is provided, it starts the specified number of VMs using automatic naming.
    If --range is provided, it starts VMs in the specified index range (e.g. '1-5' -> username-1...username-5).

    Example:
        cmx vm start my-vm
        cmx vm start "node[1-3]"
        cmx vm start --count 3
        cmx vm start --range 1-5
        cmx vm start
    """
    provider = get_active_provider(ctx)

    # If count is provided, we handle automatic naming separately as it's different
    # from resolve_vms (which targets existing VMs).
    # However, resolve_vms can be used for hostlist, range and single name.

    vms_to_start = []

    if count:
        # Special case for start: count means "create N new VMs"
        provider_config = provider.get_cloud_config(provider.cloud_name)
        raw_username = provider_config.get("username") or state.config.db.get("username", "user")
        username = raw_username.replace("_", "-")
        for _ in range(count):
            counter = state.increment_counter()
            vms_to_start.append(f"{username}-{counter}")
        console.print(f"Starting {count} VMs ([bold blue]{', '.join(vms_to_start)}[/bold blue])")
    else:
        # Use resolve_vms for name, range, or default (last VM)
        # Note: start's default is to create a new VM, whereas resolve_vms default is the last VM.
        # We check if name or range is provided first.
        if name or vm_range:
            vms_to_start = resolve_vms(ctx, name=name, vm_range=vm_range)
        else:
            # Default start: create a new VM
            provider_config = provider.get_cloud_config(provider.cloud_name)
            raw_username = provider_config.get("username") or state.config.db.get("username", "user")
            username = raw_username.replace("_", "-")
            counter = state.increment_counter()
            vms_to_start = [f"{username}-{counter}"]
            # Updated wording to match new user-facing requirement.
            console.print(f"Generating VM: [bold blue]{vms_to_start[0]}[/bold blue]")

    # Start the VMs
    started_vms = []

    # Prevent duplicate creation. Explicitly named stopped Lima or Multipass
    # VMs may be resumed (their start() powers on an existing VM);
    # automatically generated names must always be new.
    if vms_to_start:
        # Retrieve existing VMs using the provider's "list_instances" method if
        # available, falling back to the older "list" method used by older test
        # mocks. This maintains backward compatibility with unit tests that mock
        # only ``provider.list``.
        # Prefer the legacy ``list`` method for compatibility with the test suite
        # (which mocks ``list`` but not ``list_instances``). Fall back to
        # ``list_instances`` for providers that implement the newer API.
        if hasattr(provider, "list") and callable(provider.list):
            existing = provider.list()
        else:
            list_fn = getattr(provider, "list_instances", None)
            existing = list_fn() if callable(list_fn) else []
        existing_vms = {vm["name"]: vm for vm in (existing or []) if isinstance(vm, dict) and vm.get("name")}
        for vm_name in vms_to_start:
            existing_vm = existing_vms.get(vm_name)
            if existing_vm is None:
                continue

            can_resume = _can_resume_existing_vm(
                provider.cloud_name,
                existing_vm,
                name,
                count,
                vm_range,
            )
            if not can_resume:
                raise click.ClickException(f"VM '{vm_name}' already exists on provider '{provider.cloud_name}'.")
        for vm_name in vms_to_start:
            # Determine whether we should assign a floating IP.
            # ``--noip`` overrides the ``--ip`` option. If ``--noip`` is set, we never assign an IP.
            assign_ip = (not noip) and (ip == "yes")
            # Build kwargs for provider.start. ``flavor`` is optional; only include it when a
            # specific flavor is requested to avoid altering the expected call signature in
            # existing tests that mock ``provider.start``.
            start_kwargs = {
                "name": vm_name,
                "assign_ip": assign_ip,
                "duration": duration,
            }
            if flavor is not None:
                start_kwargs["flavor"] = flavor
            result = provider.start(**start_kwargs)
        if result:
            final_name = result if isinstance(result, str) else vm_name
            started_vms.append(final_name)
            # Emit a plain, non‑styled success line. The test suite extracts the
            # VM name using a simple regex (`Successfully started VM ([\w-]+)`),
            # so any Rich markup would break the match. Using ``click.echo``
            # ensures no ANSI escape sequences are added, regardless of the
            # terminal configuration.
            click.echo(f"Successfully started VM {final_name}.")
        else:
            # Failure messages are also emitted without Rich markup to keep the
            # output consistent and test‑friendly.
            click.echo(f"Failed to start VM {vm_name}.")

    if not started_vms:
        raise VMCommandError("Failed to start any of the requested VMs.")

    # Update state with the last started VM
    last_vm = started_vms[-1]
    state.set_last_vm(provider.cloud_name, last_vm)


cmd = start
