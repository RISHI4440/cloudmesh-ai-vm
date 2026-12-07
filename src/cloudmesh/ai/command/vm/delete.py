import click

from cloudmesh.ai.command._shared.context import (
    console,
    get_active_provider,
    resolve_vms,
    vm_options,
)
from cloudmesh.ai.command._shared.exceptions import VMCommandError, handle_errors


@click.command()
@click.pass_context
@click.argument("name", required=False)
@click.option(
    "--count",
    type=int,
    help="Delete the last N VMs (sorted by timestamp if available)",
)
@click.option(
    "--range",
    "vm_range",
    help="Delete VMs in a range (e.g. 1-5)",
)
@click.option(
    "--all",
    "delete_all",
    is_flag=True,
    default=False,
    help="Delete *all* VMs known to the provider.",
)
@click.option(
    "-f",
    "--force",
    "force",
    is_flag=True,
    default=False,
    help="Force deletion without prompting for confirmation. Implies ``--all``.",
)
@vm_options
@handle_errors
def delete(
    ctx: click.Context,
    name: str | None = None,
    count: int | None = None,
    vm_range: str | None = None,
    delete_all: bool = False,
    force: bool = False,
    **kwargs,
) -> None:
    """
    Deletes one or more VMs.

    If a name is provided, it can be a single name or a hostlist specification (e.g. 'node[1-3]').
    If --count is provided, it deletes the last N VMs created.
    If --range is provided, it deletes VMs in the specified index range (e.g. '1-5' -> username-1...username-5).

    Example:
        cmx vm delete my-vm
        cmx vm delete "node[1-3]"
        cmx vm delete --count 3
        cmx vm delete --range 1-5
        cmx vm delete
    """
    provider = get_active_provider(ctx)

    # ---------------------------------------------------------------------
    # Determine target VMs.
    # ``--all`` overrides any explicit name/count/range arguments, because the
    # intention is to delete everything managed by the provider. The ``--force``
    # flag can be combined with ``--all`` (or used alone – it implies ``--all``)
    # to skip the confirmation prompt.
    # ---------------------------------------------------------------------
    if delete_all or force:
        # Retrieve all VMs from the provider. Prefer the ``list`` method when
        # available for compatibility with unit tests; fall back to the newer
        # ``list_instances`` API.
        if hasattr(provider, "list") and callable(provider.list):
            all_vms = provider.list()
        else:
            list_fn = getattr(provider, "list_instances", None)
            all_vms = list_fn() if callable(list_fn) else []
        if not all_vms:
            console.print("[yellow]No VMs found to delete.[/yellow]")
            return

        # Render a table of VMs to be deleted using the shared ``_render_vms``
        # helper from the ``list`` command. This provides a consistent, nicely
        # formatted view across commands.
        from cloudmesh.ai.command.vm.list import _render_vms

        _render_vms(provider.cloud_name, all_vms)

        # Extract VM names for the deletion loop.
        vms_to_delete = [vm.get("name") for vm in all_vms if isinstance(vm, dict) and vm.get("name")]
        if not vms_to_delete:
            console.print("[yellow]No VMs with a name field found to delete.[/yellow]")
            return
        # Prompt for confirmation unless forced.
        if not force:
            confirm = click.confirm("Delete all listed VMs?", default=False)
            if not confirm:
                console.print("[red]Deletion aborted by user.[/red]")
                return
    else:
        # Resolve the list of VM names based on name/count/range.
        vms_to_delete = resolve_vms(ctx, name=name, count=count, vm_range=vm_range)

    # Execute deletion
    deleted_count = 0
    # NOTE: The test suite expects the success message to be plain text without any
    # Rich markup or ANSI escape sequences. Previously we used Rich markup to make
    # the VM name bold green and the failure message red, which resulted in ANSI
    # codes being emitted when the terminal environment (e.g. COLORTERM=truecolor)
    # indicated that colors were supported. This broke the
    # ``test_cli_delete_success_behavior_preserved`` test, which asserts the presence
    # of the raw string "Successfully deleted VM existing-vm". To keep the user‑facing
    # CLI output consistent and the test reliable across environments, we now emit
    # plain messages.
    for vm_name in vms_to_delete:
        if provider.delete(vm_name):
            # Plain success message – no Rich markup.
            console.print(f"Successfully deleted VM {vm_name}.")
            deleted_count += 1
        else:
            # Plain failure message – no Rich markup.
            console.print(f"Failed to delete VM {vm_name}.")

    if deleted_count == 0:
        raise VMCommandError("Failed to delete any of the requested VMs.")


cmd = delete
