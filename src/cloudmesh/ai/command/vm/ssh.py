import os
import subprocess

import click

from cloudmesh.ai.command._shared.context import (
    console,
    get_active_provider,
    resolve_vm_name,
    vm_options,
)
from cloudmesh.ai.command._shared.exceptions import VMCommandError, handle_errors


@click.command()
@click.argument("name", required=False)
@vm_options
@handle_errors
@click.pass_context
def ssh(ctx: click.Context, name: str | None = None, **kwargs) -> None:
    """
    Start an interactive SSH session with the VM.
    If name is omitted, the last started VM is used.
    """
    provider = get_active_provider(ctx)
    vm_name = resolve_vm_name(ctx, name)

    if not vm_name:
        raise VMCommandError("No VM specified and no last-used VM found in context.")

    # Try to get VM info to find the IP address.
    # ``provider.info`` returns a dictionary whose structure varies between
    # providers.  Most OpenStack‑based providers (Jetstream, etc.) expose the
    # address under ``ip`` / ``public_ip`` / ``address``.  The Chameleon provider
    # historically stores the floating IP under the key ``FloatingIP``.  We check
    # all known variants before falling back to a provider‑specific helper.
    info = provider.info(vm_name)
    if not info:
        raise VMCommandError(f"Could not find information for VM {vm_name}.")

    # Extract IP address (handles different provider formats)
    ip = None
    if isinstance(info, dict):
        ip = (
            info.get("ip")
            or info.get("public_ip")
            or info.get("address")
            or info.get("FloatingIP")
            or info.get("floating_ip")
        )
        # Normalise list/dict forms that may be returned by some providers.
        if isinstance(ip, list) and len(ip) > 0:
            ip = ip[0]
        elif isinstance(ip, dict):
            ip = ip.get("ip") or ip.get("address")

    # Fallback: try provider‑specific methods for floating IPs.
    if not ip:
        # ``OpenstackManager`` implements ``get_floating_ip``.
        if hasattr(provider, "get_floating_ip"):
            ip = provider.get_floating_ip(vm_name)
        # ``ChameleonManager`` implements ``get_floating_ip_from_vm``.
        elif hasattr(provider, "get_floating_ip_from_vm"):
            ip = provider.get_floating_ip_from_vm(vm_name)

    if not ip:
        raise VMCommandError(f"Could not resolve IP address for VM {vm_name}.")

    # Resolve the SSH key to use for the connection.
    # Historically the command expanded ``cloud_config["key_path"]`` directly, which
    # could point to a public key (e.g. ``~/.ssh/id_ed25519.pub``).  Using a public
    # key with ``ssh -i`` results in the ``bad permissions`` error described in the
    # issue #131.  We now delegate path resolution to the shared helper
    # ``resolve_key_path`` which returns the *public* key path and a derived key name.
    # For SSH we need the *private* key, so we strip a trailing ``.pub`` if present.
    from cloudmesh.ai.command._shared.context import state
    from cloudmesh.ai.vm.key_utils import resolve_key_path

    cloud_config = state.config.get_cloud_config(provider.cloud_name) or {}
    try:
        # ``resolve_key_path`` returns a Path to the **public** key file.
        pub_path, _ = resolve_key_path(cloud_config)
        # Derive the private key path by removing the ``.pub`` suffix if it exists.
        key_path = str(pub_path)
        if key_path.endswith(".pub"):
            key_path = key_path[:-4]
    except VMCommandError:
        # Fallback to the historic behaviour for environments where the helper
        # cannot determine a key (e.g., missing ``~/.ssh``).  This mirrors the
        # previous implementation and keeps backward compatibility.
        key_path = cloud_config.get("key_path", "~/.ssh/id_rsa")
        key_path = os.path.expanduser(key_path)
        # If the fallback path points to a public key, strip ``.pub`` as a best‑effort.
        if key_path.endswith(".pub"):
            key_path = key_path[:-4]

    # The cloud configuration historically used the key "username" for the SSH user.
    # Some older configs may still have "user".  Fall back to "ubuntu" if neither is set.
    # Determine the SSH login user.  The configuration historically used the key
    # ``user`` for the remote username (e.g. ``cc`` for Chameleon).  Some older
    # configurations contain a ``username`` field that stores an internal
    # identifier (e.g. ``gregor-chameleon-tacc``) and *should not* be used for
    # SSH.  We therefore prefer ``user`` if present; otherwise we fall back to
    # a sensible per‑provider default: ``cc`` for Chameleon, ``ubuntu`` for
    # generic OpenStack clouds.
    if "user" in cloud_config:
        user = cloud_config["user"]
    else:
        # ``username`` may exist but is not a login name – ignore it.
        if provider.cloud_name == "chameleon":
            user = "cc"
        else:
            user = "ubuntu"

    # Build the SSH command
    # -t forces pseudo-terminal allocation which is needed for interactive shells
    ssh_cmd = [
        "ssh",
        "-i",
        key_path,
        "-o",
        "StrictHostKeyChecking=no",
        "-o",
        "UserKnownHostsFile=/dev/null",
        "-t",
        f"{user}@{ip}",
    ]

    console.print(f"[bold blue]Connecting to {vm_name} at {ip}...[/bold blue]")

    try:
        # Use subprocess.run without capture_output to allow interactive session
        subprocess.run(ssh_cmd)
    except KeyboardInterrupt:
        pass
    except Exception as e:
        raise VMCommandError(f"SSH connection failed: {e}")


cmd = ssh
