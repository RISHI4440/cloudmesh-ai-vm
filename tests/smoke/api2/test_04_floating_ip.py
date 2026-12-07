import pytest

from .banner_signature import banner_signature


@banner_signature
def test_floating_ip_reuse(simple_vm):
    if simple_vm.cfg.name != "jetstream":
        pytest.skip("Currently validated only on Jetstream")

    provider = simple_vm.provider
    name = simple_vm.vm_name

    existing_ip = provider._get_floating_ip(name)
    assert existing_ip, "VM has no floating IP"

    assigned_ip = provider.assign_floating_ip(name)

    assert assigned_ip == existing_ip
    assert provider._get_floating_ip(name) == existing_ip


@banner_signature
def test_floating_ip_lifecycle(simple_vm):
    import time

    if simple_vm.cfg.name != "jetstream":
        pytest.skip("Currently validated only on Jetstream")

    provider = simple_vm.provider
    name = simple_vm.vm_name

    original_ip = provider._get_floating_ip(name)
    assert original_ip, "VM has no floating IP"

    try:
        assert provider.release_floating_ip(name) is True

        for _ in range(12):
            if not provider._get_floating_ip(name):
                break
            time.sleep(5)

        assert not provider._get_floating_ip(name)

    finally:
        new_ip = provider.assign_floating_ip(name)
        assert new_ip, "Failed to restore floating IP"

    for _ in range(12):
        if provider._get_floating_ip(name) == new_ip:
            break
        time.sleep(5)

    assert provider._get_floating_ip(name) == new_ip

    for _ in range(12):
        result = provider.run_command(name, "echo API2_IP_OK")
        if result.strip() == "API2_IP_OK":
            break
        time.sleep(5)

    assert result.strip() == "API2_IP_OK"
