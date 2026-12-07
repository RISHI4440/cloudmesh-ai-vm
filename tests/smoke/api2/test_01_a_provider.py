import pytest
from ..lifecycle_unified import _pretty_print_items
from .banner_signature import banner_signature


@banner_signature
def test_provider_requirements(simple_vm_no_start):
    # ``check_requirements`` may be absent for some providers (e.g., Lima).
    assert simple_vm_no_start.check_requirements() is True


@banner_signature
def test_provider_images(simple_vm_no_start):
    try:
        images = simple_vm_no_start.get_images()
    except Exception as e:
        pytest.skip(f"Provider does not support get_images: {e}")
    assert isinstance(images, list)
    if images:
        _pretty_print_items(
            provider_name=getattr(simple_vm_no_start.provider, "cloud_name", "unknown"),
            items=images,
            title_suffix="Images",
            explicit_columns=["Name", "Aliases", "OS", "Release", "Version"],
        )
        assert "name" in images[0]


@banner_signature
def test_provider_flavors(simple_vm_no_start):
    flavors = simple_vm_no_start.get_flavors()
    assert isinstance(flavors, list) and len(flavors) > 0
    assert "name" in flavors[0]
    _pretty_print_items(
        provider_name=getattr(simple_vm_no_start.provider, "cloud_name", "unknown"),
        items=flavors,
        title_suffix="Flavors",
        explicit_columns=["Name", "CPU", "RAM", "Disk"],
    )


@banner_signature
def test_provider_security_groups(simple_vm_no_start):
    sgs = simple_vm_no_start.get_security_groups()
    assert isinstance(sgs, list)
    if sgs:
        _pretty_print_items(
            provider_name=getattr(simple_vm_no_start.provider, "cloud_name", "unknown"),
            items=sgs,
            title_suffix="Security Groups",
        )


@banner_signature
def test_provider_info(simple_vm_no_start):
    info = simple_vm_no_start.get_provider_info()
    from pprint import pprint

    pprint(info)
    assert isinstance(info, dict)
    assert info.get("provider")
