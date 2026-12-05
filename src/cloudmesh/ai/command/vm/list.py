import click

from cloudmesh.ai.command._shared.context import (
    get_active_provider,
    vm_options,
)
from cloudmesh.ai.command._shared import ui
from cloudmesh.ai.command._shared.exceptions import handle_errors
from cloudmesh.ai.command._shared.ui import render_table


# ---------------------------------------------------------------------------
# Click command group for ``cmx vm list`` and related sub‑commands.
# ---------------------------------------------------------------------------
@click.group(name="list", invoke_without_command=True)
@click.pass_context
def list_group(ctx):
    """VM list command group.

    When invoked without a sub‑command (e.g. ``cmx vm list``) we default to the
    ``list_vms`` command, preserving the original CLI behaviour expected by the
    smoke tests.
    """
    # If no sub‑command is provided, invoke the primary ``list_vms`` implementation.
    if ctx.invoked_subcommand is None:
        ctx.invoke(list_vms)


def _render_vms(cloud_name, vms):
    """Render VM list output using the shared Rich ``render_table`` helper.

    The original (pre‑refactor) implementation displayed a Rich table with a
    frame/box, which is the format expected by downstream consumers and the
    documentation.  A previous change replaced that with a plain, space‑delimited
    output to work around a parsing issue in the Lima smoke test.  The issue has
    been resolved in the test suite, so we restore the rich table to keep the
    CLI output consistent across providers.
    """
    if not vms:
        return False

    # Column definitions – order mirrors the historic output.
    headers = ["Name", "Status", "IP", "Image", "Flavor", "TTL", "Networks"]
    rows: list[list[str]] = []
    for vm in vms:
        # ``vm`` may be a dict, a dataclass, or an object with attribute access.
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
        if isinstance(networks, (list, tuple)):
            networks = ", ".join(str(n) for n in networks)
        rows.append(
            [
                str(name),
                str(status),
                str(ip),
                str(image),
                str(flavor),
                str(ttl),
                str(networks),
            ]
        )

    # Title includes the provider name for clarity.
    title = f"VMs on {cloud_name}"
    # Prevent the "Name" column from being truncated or wrapped, ensuring the
    # full VM identifier is preserved in CLI output.
    render_table(title, headers, rows, no_wrap=["Name"])
    return True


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
