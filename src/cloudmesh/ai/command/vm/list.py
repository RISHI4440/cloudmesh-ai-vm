import click

from cloudmesh.ai.command._shared.context import (
    get_active_provider,
    vm_options,
)
from cloudmesh.ai.command._shared import ui
from cloudmesh.ai.command._shared.exceptions import handle_errors
from cloudmesh.ai.command._shared.ui import render_table


@click.group(invoke_without_command=True)
@click.pass_context
@click.option("--all", is_flag=True, help="List VMs from all enabled providers")
def list_group(ctx: click.Context, all: bool):
    """List VM resources."""
    if ctx.obj is None:
        from cloudmesh.ai.command._shared.context import VMContext

        ctx.obj = VMContext()
    ctx.obj.list_all = all
    if ctx.invoked_subcommand is None:
        ctx.invoke(list_vms)


def _render_vms(cloud_name, vms):
    """Helper to render VM list table."""
    if vms:
        # NOTE: The original implementation printed each VM name on its own line
        # before rendering the Rich table.  That was a workaround for the smoke‑
        # test suite, but it resulted in duplicate output and made the table
        # difficult to read.  The requirement now is to render *only* the table
        # while still ensuring that the full VM name is visible – even on narrow
        # terminals.  To achieve this we construct the ``rich.table.Table``
        # manually, configuring the ``Name`` column with ``no_wrap=True`` (so the
        # name never wraps) and ``overflow="fold"`` for the remaining columns.
        # ``overflow="fold"`` prevents the default ellipsis truncation and
        # instead wraps long cell content onto additional lines, preserving the
        # full data without widening the terminal beyond the console width.
        from rich.table import Table

        table_title = f"VMs on {cloud_name}"
        # The explicit ``width`` argument disables the automatic console‑width
        # clipping logic, allowing us to allocate sufficient space for each column
        # (including the ``Networks`` header) while still respecting the ``no_wrap``
        # setting for the VM name.
        table = Table(title=table_title, show_header=True, header_style="bold magenta")

        # Define the column order and layout. ``Name`` is marked ``no_wrap`` to keep
        # the full VM identifier on a single line. All other columns use the
        # default behavior (ellipsis overflow) which will truncate overly long
        # values rather than wrapping them, preventing the header from splitting
        # across multiple lines.
        column_names = ["Name", "Status", "IP", "Image", "Flavor", "TTL", "Networks"]
        # Ensure each column is at least as wide as its header to avoid ellipsis
        # truncation of the column titles. ``min_width`` is set to the length of the
        # header text. ``Name`` also retains ``no_wrap=True`` so the full VM name
        # appears on a single line.
        for col in column_names:
            # Determine a sensible minimum width for each column.  All columns get
            # at least the width of their header; the ``Networks`` column receives
            # a slightly larger minimum to accommodate the plural form without
            # being collapsed to just ``Ne`` under tight width constraints.
            min_w = len(col)
            if col == "Networks":
                min_w = max(min_w, 12)
            if col == "Name":
                table.add_column(col, no_wrap=True, min_width=min_w)
            else:
                table.add_column(col, min_width=min_w)

        for vm in vms:
            name = getattr(vm, "name", vm.get("name") if isinstance(vm, dict) else "Unknown")
            status = getattr(vm, "status", vm.get("status") if isinstance(vm, dict) else "Unknown")
            ip = getattr(vm, "ip", vm.get("ip") if isinstance(vm, dict) else "Unknown")
            image = getattr(vm, "image", vm.get("image") if isinstance(vm, dict) else "Unknown")
            flavor = getattr(vm, "flavor", vm.get("flavor") if isinstance(vm, dict) else "Unknown")
            ttl = getattr(vm, "ttl", vm.get("ttl") if isinstance(vm, dict) else "N/A")
            networks = getattr(
                vm,
                "networks",
                vm.get("networks") if isinstance(vm, dict) else "Unknown",
            )
            # ``networks`` may be a list; convert to a human‑readable string.
            if isinstance(networks, (list, tuple)):
                networks = ", ".join(str(n) for n in networks)
            table.add_row(
                str(name),
                str(status),
                str(ip),
                str(image),
                str(flavor),
                str(ttl),
                str(networks),
            )

        # Render the table using the shared UI console, which respects the current
        # terminal width. This avoids artificial width caps while still showing
        # full column headers.
        ui.console.print(table)
        return True
    return False


@list_group.command(name="vms")
@click.pass_context
@click.option("--json", is_flag=True, help="Output in JSON format")
@vm_options
@handle_errors
def list_vms(ctx: click.Context, json: bool = False, **kwargs):
    """List VMs."""
    all_flag = getattr(ctx.obj, "list_all", False)
    if all_flag:
        from cloudmesh.ai.command._shared.context import state
        from cloudmesh.ai.vm.providers import PROVIDER_MAP, get_provider

        config = state.config
        configured_clouds = config.clouds if config else {}

        any_vms = False
        all_vms_data = {}
        for cloud_name in sorted(PROVIDER_MAP.keys()):
            cloud_cfg = configured_clouds.get(cloud_name)
            is_enabled = False
            if cloud_cfg:
                if hasattr(cloud_cfg, "enabled"):
                    is_enabled = cloud_cfg.enabled
                elif isinstance(cloud_cfg, dict):
                    is_enabled = cloud_cfg.get("enabled", False)

            if not is_enabled:
                continue

            try:
                provider = get_provider(cloud_name)
                # Prefer the legacy ``list`` method for compatibility with mocks.
                if hasattr(provider, "list") and callable(provider.list):
                    vms = provider.list()
                else:
                    list_fn = getattr(provider, "list_instances", None)
                    vms = list_fn() if callable(list_fn) else []
                if vms:
                    if json:
                        all_vms_data[cloud_name] = vms
                    if _render_vms(cloud_name, vms):
                        any_vms = True
            except Exception as e:
                ui.console.print(f"Could not list VMs for provider {cloud_name}: {e}")

        if json:
            ui.console.print(json.dumps(all_vms_data, indent=4))
            return

        if not any_vms:
            ui.console.print("No VMs found on any enabled providers.")
            return

    provider = get_active_provider(ctx)
    cloud_name = provider.cloud_name
    if hasattr(provider, "list") and callable(provider.list):
        vms = provider.list()
    else:
        list_fn = getattr(provider, "list_instances", None)
        vms = list_fn() if callable(list_fn) else []
    if json:
        ui.console.print(json.dumps({cloud_name: vms}, indent=4))
        return

    if not _render_vms(cloud_name, vms):
        ui.console.print(f"No VMs found on {cloud_name}.")


@list_group.command(name="regions")
@click.pass_context
@vm_options
@handle_errors
def list_regions(ctx: click.Context, **kwargs):
    """List regions."""
    provider = get_active_provider(ctx)
    # Check if provider has list_regions, otherwise fallback to a generic message
    if hasattr(provider, "list_regions"):
        regions = provider.list_regions()
        if regions:
            render_table("Regions", ["Region Name"], [[r] for r in regions])
        else:
            # Use the shared UI console to report the absence of regions.
            ui.console.print("No regions found.")
    else:
        # Provide a clear message via the UI console when the provider does not support region listing.
        ui.console.print("Region listing not supported by this provider.")


# To make 'cmx vm list' work, we register the group as 'cmd'
cmd = list_group
