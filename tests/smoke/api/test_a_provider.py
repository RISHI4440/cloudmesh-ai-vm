"""Phase A – Provider‑level checks that do not require a running VM.

These tests validate that the provider implementation can list images, flavors,
security groups and basic provider information. They run quickly because no VM
is started.
"""


def test_provider_requirements(provider_obj):
    """If the provider implements ``check_requirements`` ensure it returns True.

    Not all local providers define this method (e.g., ``Lima`` inherits the base
    implementation which always returns ``True``).  The test therefore guards
    the call with ``hasattr`` to avoid ``AttributeError``.
    """
    if hasattr(provider_obj, "check_requirements"):
        assert provider_obj.check_requirements() is True


def test_provider_images(provider_obj):
    images = provider_obj.get_images()
    assert isinstance(images, list)
    # The list may be empty on a minimal host – in that case we only check the type.
    if images:
        assert "name" in images[0]


def test_provider_flavors(provider_obj):
    flavors = provider_obj.get_flavors()
    assert isinstance(flavors, list) and len(flavors) > 0
    assert "name" in flavors[0]


def test_provider_security_groups(provider_obj):
    sgs = provider_obj.get_security_groups()
    assert isinstance(sgs, list)


def test_provider_info(provider_obj):
    info = provider_obj.get_provider_info()
    assert isinstance(info, dict)
    # ``provider`` key is part of the expected schema.
    assert info.get("provider")
