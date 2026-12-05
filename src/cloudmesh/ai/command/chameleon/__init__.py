"""Chameleon specific CLI command group.

This module defines a top‑level ``chameleon`` group that can host commands
relevant to the Chameleon OpenStack cloud.  Sub‑commands are loaded lazily from
the same package directory using the project's ``load_commands_recursively``
utility, mirroring the implementation of the existing ``key`` and ``vm`` groups.
"""

import click
import os

from cloudmesh.ai.command._shared.utils import load_commands_recursively


@click.group()
def chameleon_group() -> None:
    """Commands that operate on the Chameleon cloud provider.

    The group itself does not enforce any environment variables; individual
    commands (e.g., ``limits``) take responsibility for ensuring the appropriate
    OpenStack configuration (``OS_CLOUD=chameleon``) is present.
    """
    # No additional initialisation required.
    pass


# Dynamically load any sub‑commands placed in this package (e.g., limits).
COMMANDS_DIR = os.path.dirname(__file__)
load_commands_recursively(chameleon_group, COMMANDS_DIR, "cloudmesh.ai.command.chameleon")
