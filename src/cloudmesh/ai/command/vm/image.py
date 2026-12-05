import click

from cloudmesh.ai.command._shared.context import (
    console,
    get_active_provider,
    vm_options,
)
from cloudmesh.ai.command._shared.exceptions import handle_errors
from cloudmesh.ai.command._shared.ui import render_table


@click.command()
@click.pass_context
@vm_options
@handle_errors
def image(ctx: click.Context, **kwargs):
    """List available VM image."""
    provider = get_active_provider(ctx)
    # Some providers (e.g., Lima) do not implement an ``get_images`` method and will
    # raise ``ProviderFeatureNotSupported``. In such cases the CLI should simply
    # report that no images are available rather than aborting with an error.
    try:
        imgs = provider.get_images()  # Adjusted to use get_images() from MultipassManager
    except Exception as e:
        # ``ProviderFeatureNotSupported`` (a subclass of ``VMProviderError``) is the
        # expected exception for providers without image support. Treat it as an
        # empty result set.
        from cloudmesh.ai.vm.exceptions import ProviderFeatureNotSupported

        if isinstance(e, ProviderFeatureNotSupported):
            imgs = []
        else:
            raise
    if imgs:
        columns = ["Name", "ID"]
        rows = [[img.get("name", "Unknown"), img.get("id", "Unknown")] for img in imgs]
        render_table("Available VM Images", columns, rows)
    else:
        console.print("No images found.")


cmd = image
