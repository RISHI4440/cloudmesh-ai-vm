"""Show or verify OpenStack quota limits for the Chameleon cloud.

The command mirrors the functionality described in issue #185. It executes the
``openstack limits show --absolute -f json`` command (via the ``openstack``
CLI) and either prints the raw limits or verifies that critical resources have
capacity left (``--verify`` flag).

Only the standard library and the existing Cloudmesh helper utilities are used.
"""

import click
import json
import os
import shutil
import subprocess
import yaml

from cloudmesh.ai.command._shared.context import console
from cloudmesh.ai.command._shared.exceptions import handle_errors
from cloudmesh.ai.command._shared.ui import render_table


@click.command()
@click.option(
    "--verify",
    is_flag=True,
    help="Verify whether a new VM could be started based on current quotas.",
)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Print limits as JSON instead of a table.",
)
@click.option(
    "--yaml",
    "as_yaml",
    is_flag=True,
    help="Print limits as YAML instead of a table.",
)
@click.pass_context
@handle_errors
def limits(ctx: click.Context, verify: bool, as_json: bool = False, as_yaml: bool = False) -> None:
    """Display absolute limits for the Chameleon OpenStack cloud.

    Without ``--verify`` the command simply prints each ``Name: Value`` pair.
    With ``--verify`` it checks a set of critical resources (instances, CPU
    cores, RAM, floating IPs, keypairs, volumes) and reports any exhausted
    quotas. The command exits with status ``1`` if verification fails.
    """

    # Ensure the ``openstack`` client is available.
    openstack_exe = shutil.which("openstack")
    if not openstack_exe:
        console.print("[red]Error: `openstack` CLI not found in PATH.[/red]")
        ctx.exit(1)

    # Preserve any existing OS_CLOUD setting; default to ``chameleon`` for this command.
    original_cloud = os.environ.get("OS_CLOUD")
    if not original_cloud:
        os.environ["OS_CLOUD"] = "chameleon"

    try:
        result = subprocess.run(
            [openstack_exe, "limits", "show", "--absolute", "-f", "json"],
            capture_output=True,
            text=True,
            check=True,
        )
    except subprocess.CalledProcessError as e:
        console.print(f"[red]Failed to retrieve limits: {e}[/red]")
        ctx.exit(1)
    finally:
        # Restore the original OS_CLOUD environment variable.
        if original_cloud is None:
            os.environ.pop("OS_CLOUD", None)
        else:
            os.environ["OS_CLOUD"] = original_cloud

    # Parse JSON output.
    try:
        limits_data = json.loads(result.stdout)
    except json.JSONDecodeError:
        console.print("[red]Unable to parse limits output as JSON.[/red]")
        ctx.exit(1)

    # If only printing, honour the requested output format.
    if not verify:
        # JSON output – raw data structure (list of dicts) makes it easy to process.
        if as_json:
            console.print(json.dumps(limits_data, indent=2, sort_keys=True))
            return
        # YAML output – also dump the raw list for consistency.
        if as_yaml:
            yaml_str = yaml.safe_dump(limits_data, sort_keys=False, default_flow_style=False)
            console.print(yaml_str)
            return
        # Default human‑readable table.
        rows = []
        for entry in limits_data:
            name = entry.get("Name")
            value = entry.get("Value")
            rows.append([name, value])
        render_table(
            title="Chameleon Limits",
            columns=["Name", "Value"],
            rows=rows,
        )
        return

    # --- Verification mode -------------------------------------------------
    # Mapping of (maximum quota name, used quota name, human readable label)
    checks = [
        ("instances", "instances_used", "Instances"),
        ("total_cores", "total_cores_used", "CPU cores"),
        ("total_ram", "total_ram_used", "RAM (MiB)"),
        ("floating_ips", "floating_ips_used", "Floating IPs"),
        ("keypairs", "keypairs_used", "Keypairs"),
        ("volumes", "volumes_used", "Volumes"),
        ("total_volumes", "total_volumes_used", "Total volumes"),
    ]

    # Convert the list of dicts into a lookup table for easier access.
    limits_lookup = {entry["Name"]: entry["Value"] for entry in limits_data}

    problems = []
    for max_name, used_name, label in checks:
        max_val = limits_lookup.get(max_name)
        used_val = limits_lookup.get(used_name)
        if max_val is None or used_val is None:
            # If the specific field is missing we simply skip the check.
            continue
        # ``-1`` means unlimited – treat it as no restriction.
        if isinstance(max_val, int) and max_val != -1:
            if used_val >= max_val:
                problems.append(f"{label} quota exhausted (used {used_val}/{max_val})")

    if problems:
        console.print("[red]Quota verification failed:[/red]")
        for p in problems:
            console.print(f" - {p}")
        ctx.exit(1)
    else:
        console.print("[green]All critical resource limits have available capacity.[/green]")


# Export the Click command object so that ``load_commands_recursively`` can
# register it under the ``chameleon`` group.
cmd = limits
