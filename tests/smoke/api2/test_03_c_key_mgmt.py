from .banner_signature import banner_signature


@banner_signature
def test_upload_key(simple_vm):
    assert simple_vm.upload_key(name=f"{simple_vm.vm_name}-key") is True


@banner_signature
def test_key_presence(simple_vm):
    assert simple_vm.verify_key(name=f"{simple_vm.vm_name}-key") is True


@banner_signature
def test_delete_key(simple_vm):
    assert simple_vm.delete_key(name=f"{simple_vm.vm_name}-key") is True


@banner_signature
def test_key_absence(simple_vm):
    assert not simple_vm.verify_key(name=f"{simple_vm.vm_name}-key")
