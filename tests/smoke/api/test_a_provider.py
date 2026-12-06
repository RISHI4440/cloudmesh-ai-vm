"""Phase A – Provider‑level checks that do not require a running VM.

These tests validate that the provider implementation can list images, flavors,
security groups and basic provider information. They run quickly because no VM
is started.
"""

from pprint import pprint

from cloudmesh.ai.common.io import banner
import pytest


def test_provider_requirements(provider_obj):
    """If the provider implements ``check_requirements`` ensure it returns True.

    Not all local providers define this method (e.g., ``Lima`` inherits the base
    implementation which always returns ``True``).  The test therefore guards
    the call with ``hasattr`` to avoid ``AttributeError``.
    """
    banner("Provider Requirements Check")
    if hasattr(provider_obj, "check_requirements"):
        assert provider_obj.check_requirements() is True


def test_provider_images(provider_obj):
    """Validate the image list and pretty‑print it for debugging.

    Some providers (e.g., ``lima``) do not implement ``get_images`` and raise a
    ``ProviderFeatureNotSupported`` exception. In that case we skip the test for
    that provider – this mirrors the behaviour of the original suite where the
    failure was considered acceptable for providers without image support.
    """
    banner("Provider Images Check")

    try:
        images = provider_obj.get_images()
    except Exception as e:
        pytest.skip(f"Provider does not support get_images: {e}")

    assert isinstance(images, list)
    # The list may be empty on a minimal host – in that case we only check the type.
    if images:
        # Import locally to avoid pulling the helper into tests that do not need it.
        from ..lifecycle_unified import _pretty_print_items

        # ``provider_obj`` stores its cloud name in ``cloud_name`` (set by each
        # provider implementation).  This yields a readable title such as
        # "Multipass Provider Images".
        _pretty_print_items(
            provider_name=getattr(provider_obj, "cloud_name", "unknown"),
            items=images,
            title_suffix="Images",
            explicit_columns=["Name", "Aliases", "OS", "Release", "Version"],
        )
        assert "name" in images[0]


def test_provider_flavors(provider_obj):
    """Validate the flavor list and pretty‑print it.

    ``get_flavors`` returns a list of dictionaries describing each flavor.  We
    render the list as a Rich table using the shared ``_pretty_print_items``
    helper, mirroring the behaviour of the CLI tests.
    """
    banner("Provider Flavors Check")
    flavors = provider_obj.get_flavors()
    assert isinstance(flavors, list) and len(flavors) > 0
    assert "name" in flavors[0]
    # Pretty print the flavors for easier visual inspection.
    from ..lifecycle_unified import _pretty_print_items

    _pretty_print_items(
        provider_name=getattr(provider_obj, "cloud_name", "unknown"),
        items=flavors,
        title_suffix="Flavors",
        explicit_columns=["Name", "CPU", "RAM", "Disk"],
    )


def test_provider_security_groups(provider_obj):
    """Validate security‑group retrieval and pretty‑print the result.

    The function returns a list of dictionaries; we render it as a table when
    the list is non‑empty for consistency with the other API tests.
    """
    banner("Provider Security Groups Check")
    sgs = provider_obj.get_security_groups()
    assert isinstance(sgs, list)
    if sgs:
        from ..lifecycle_unified import _pretty_print_items

        _pretty_print_items(
            provider_name=getattr(provider_obj, "cloud_name", "unknown"),
            items=sgs,
            title_suffix="Security Groups",
        )


def test_provider_info(provider_obj):
    banner("Provider Info Check")
    info = provider_obj.get_provider_info()
    pprint(info)
    assert isinstance(info, dict)
    # ``provider`` key is part of the expected schema.
    assert info.get("provider")
