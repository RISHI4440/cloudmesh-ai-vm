============================= test session starts ==============================
platform darwin -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0 -- /Users/grey/work/cloudmesh-ai-cm-11-23-2026/cloudmesh-ai-vm/.venv/bin/python3.15
cachedir: .pytest_cache
rootdir: /Users/grey/work/cloudmesh-ai-vm
configfile: pyproject.toml
plugins: platformdirs-4.14.9, anyio-4.16.0
collecting ... {'clouds': {'aws': {'enabled': False,
                    'image': 'ami-xxxxxxxxxxxxxxxxx',
                    'name': 'aws',
                    'region': 'us-east-1'},
            'chameleon': {'enabled': True,
                          'flavor': 'm1.small',
                          'image': 'CC-Ubuntu24.04',
                          'key_name': 'gvonlaszewski',
                          'key_path': '~/.ssh/id_rsa.pub',
                          'name': 'chameleon',
                          'region_name': 'KVM@TACC',
                          'telemetry': False,
                          'username': 'gregor-chameleon-tacc'},
            'docker': {'enabled': True,
                       'flavor': 'default',
                       'image': 'ubuntu:latest',
                       'key_path': '~/.ssh/id_rsa.pub',
                       'name': 'docker'},
            'jetstream': {'enabled': True,
                          'flavor': 'm3.small',
                          'image': 'Featured-Minimal-Ubuntu24',
                          'key_name': 'gvonlaszewski',
                          'key_path': '~/.ssh/id_rsa.pub',
                          'name': 'jetstream',
                          'username': 'gvonlaszewski'},
            'lima': {'enabled': True,
                     'key_path': '~/.ssh/id_rsa.pub',
                     'name': 'lima',
                     'template': 'ubuntu',
                     'username': 'lima-gregor'},
            'multipass': {'enabled': True,
                          'image': 22.04,
                          'key_path': '~/.ssh/id_rsa.pub',
                          'name': 'multipass'}},
 'counter': 362,
 'default_cloud': 'chameleon',
 'last_vm': {'aws': 'test-vm',
             'base': 'c8a82447-dab0-450b-b5c3-ee92cf209719',
             'chameleon': 'gregor-smoke-chameleon-vm-f0c310',
             'default': 'cloudmesh-user-17',
             'jetstream': 'test-named-cloudmesh-gregor-jetstream-vm',
             'lima': 'gregor-lima-smoke-a06e88',
             'mock-cloud': 'test-vm',
             'multipass': 'gregor-smoke-multipass-vm-ecd71f'},
 'telemetry': False,
 'username': 'cloudmesh-gregor'}
collected 1 item

tests/smoke/chameleon/test-chameleon-smoke.py::test_chameleon_smoke
# ----------------------------------------------------------------------
# Running provider lifecycle for chameleon
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
# Provider chameleon requirements check completed
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
# Provider chameleon images
# ----------------------------------------------------------------------

Authentication at site KVM@TACC...

# ----------------------------------------------------------------------
# Provider chameleon flavors
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
# Provider chameleon cleanup of stale VM test-gregor-chameleon-tacc-smoke-3f9b25
# ----------------------------------------------------------------------

Deleting Chameleon VM: test-gregor-chameleon-tacc-smoke-3f9b25
Checking server: test-gregor-chameleon-tacc-smoke-a0cbe5 (ef9b67a7-0350-4a09-829c-10fa5dcb3bcb)
Notice: 'test-gregor-chameleon-tacc-smoke-3f9b25' did not match directly, but exactly one server was found. Targeting: test-gregor-chameleon-tacc-smoke-a0cbe5
2026-12-02 21:29:38 - cloudmesh - ERROR - CHI release_floating_ip failed for test-gregor-chameleon-tacc-smoke-a0cbe5: NotFoundException: 404: Client Error for url: https://kvm.tacc.chameleoncloud.org:8774/v2.1/servers/ef9b67a7-0350-4a09-829c-10fa5dcb3bcb/action, The resource could not be found.
Successfully deleted server: test-gregor-chameleon-tacc-smoke-a0cbe5 (ef9b67a7-0350-4a09-829c-10fa5dcb3bcb)

# ----------------------------------------------------------------------
# Provider chameleon starting VM test-gregor-chameleon-tacc-smoke-3f9b25
# ----------------------------------------------------------------------


Starting VM test-gregor-chameleon-tacc-smoke-3f9b25...
Keypair gvonlaszewski exists but does not match local key. Updating...
✅ Keypair gvonlaszewski updated with local key
Launching VM with the following configuration:
  Server Name:    test-gregor-chameleon-tacc-smoke-3f9b25
  Image:          CC-Ubuntu24.04
  Flavor:         m1.small
  Key Name:       gvonlaszewski
  Security Group: default
  Lease Length:   1:00:00
Waiting for lease to start...
Lease res-test-gregor-chameleon-tacc-smoke-3f9b25 has reached status active
Checking/Creating lease for res-test-gregor-chameleon-tacc-smoke-3f9b25...
Waiting for lease to start...
Lease res-test-gregor-chameleon-tacc-smoke-3f9b25 has reached status active
Lease res-test-gregor-chameleon-tacc-smoke-3f9b25 is active (ID: 43445328-a4ba-4ae3-9fd0-106aeed2eab1). Proceeding to launch VM...
Launching server instance...
Waiting for server test-gregor-chameleon-tacc-smoke-3f9b25's status to become ACTIVE. This typically takes 10 minutes for baremetal, but can take up to 20 minutes.
Server has moved to status ACTIVE
Server: test-gregor-chameleon-tacc-smoke-3f9b25
  ID: 072e1950-4acd-4db7-9117-fd56667b3926
  Status: ACTIVE
  Image Name: CC-Ubuntu24.04
  Flavor Name: reservation:bf22c058-ee7e-4504-b5b2-194a4e151386
  Network Name: sharednet1
  Addresses: {'sharednet1': [{'version': 4, 'addr': '10.56.0.124', 'OS-EXT-IPS:type': 'fixed', 'OS-EXT-IPS-MAC:mac_addr': 'fa:16:3e:d8:85:35'}]}
  Created at: 2026-12-03T02:30:05Z
  Keypair: gvonlaszewski
  Host ID: 235d0fd84bb8f94debe9c537b022113483e83ffc19bf5f219280524b
  Reservation ID: None
  Host Status: None
  Hypervisor Hostname: None
  Is Locked: False
Waiting for server test-gregor-chameleon-tacc-smoke-3f9b25's status to become ACTIVE. This typically takes 10 minutes for baremetal, but can take up to 20 minutes.
Server has moved to status ACTIVE
Associating a floating IP (polling for ready port)...
✅ Floating IP associated: 129.114.26.208
Configuring security groups for SSH and ICMP...
✅ Found existing security group: gregor-chameleon-tacc-allow-ssh
  Warning: Could not add tcp rule: Security group rule already exists. Rule id is 3355d31d-0075-43ac-a557-e03a5d23af58.
Neutron server returns request_ids: ['req-c701f6df-4ea3-44f7-88d6-1b2374774252']
  Warning: Could not add icmp rule: Security group rule already exists. Rule id is f7eeaace-7468-42c1-8501-fb534689a8ac.
Neutron server returns request_ids: ['req-7d51372c-1cc3-4416-bb6a-883500d6f7da']
✅ Security group gregor-chameleon-tacc-allow-ssh configured with SSH and ICMP rules
✅ Cleared stale host key for 129.114.26.208 to ensure seamless SSH connection

VM is ready! You can SSH in using:
ssh -i /private/var/folders/q5/s8_pcggn5f73xnz11zjqrhlw0000gp/T/pytest-of-grey/pytest-162/test_chameleon_smoke0/id_rsa.pub -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null cc@129.114.26.208

# ----------------------------------------------------------------------
# Provider chameleon waiting for VM test-gregor-chameleon-tacc-smoke-3f9b25 to reach running status
# ----------------------------------------------------------------------

2026-12-02 21:30:18 - cloudmesh - INFO - Waiting for VM test-gregor-chameleon-tacc-smoke-3f9b25 to reach status active...
2026-12-02 21:30:20 - cloudmesh - INFO - VM test-gregor-chameleon-tacc-smoke-3f9b25 reached status active.

# ----------------------------------------------------------------------
# Provider chameleon connectivity check for VM test-gregor-chameleon-tacc-smoke-3f9b25
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
# Provider chameleon SSH key management for VM test-gregor-chameleon-tacc-smoke-3f9b25
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
# Provider chameleon uploading SSH key for VM test-gregor-chameleon-tacc-smoke-3f9b25
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
# Provider chameleon verifying SSH key presence for VM test-gregor-chameleon-tacc-smoke-3f9b25
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
# Provider chameleon deleting SSH key for VM test-gregor-chameleon-tacc-smoke-3f9b25
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
# Provider chameleon verifying SSH key deletion for VM test-gregor-chameleon-tacc-smoke-3f9b25
# ----------------------------------------------------------------------

Benchmark saved to /Users/grey/work/cloudmesh-ai-vm-results/gregor/smoke/chameleon-smoke-gregor-dev4-2026-12-02--21-30.txt and /Users/grey/work/cloudmesh-ai-vm-results/gregor/smoke/json/chameleon-smoke-gregor-dev4-2026-12-02--21-30.json
FAILED

=================================== FAILURES ===================================
_____________________________ test_chameleon_smoke _____________________________

tmp_path = PosixPath('/private/var/folders/q5/s8_pcggn5f73xnz11zjqrhlw0000gp/T/pytest-of-grey/pytest-162/test_chameleon_smoke0')
ssh_key = ('/private/var/folders/q5/s8_pcggn5f73xnz11zjqrhlw0000gp/T/pytest-of-grey/pytest-162/test_chameleon_smoke0/id_rsa', '/private/var/folders/q5/s8_pcggn5f73xnz11zjqrhlw0000gp/T/pytest-of-grey/pytest-162/test_chameleon_smoke0/id_rsa.pub')

    @pytest.mark.skipif(
        CHAMELEON_CONFIG is None,
        reason="Chameleon provider configuration not found in PROVIDER_CONFIGS",
    )
    def test_chameleon_smoke(tmp_path, ssh_key):
        """Run the unified lifecycle test for the Chameleon provider.

        Parameters
        ----------
        tmp_path: pathlib.Path
            Temporary directory fixture provided by ``pytest``.
        ssh_key: tuple[str, str]
            Tuple of (private_key_path, public_key_path) generated by the
            ``ssh_key`` fixture.
        """
        # ``run_provider_lifecycle`` expects the provider configuration as the
        # first argument, followed by ``tmp_path`` and ``ssh_key``.
>       run_provider_lifecycle(CHAMELEON_CONFIG, tmp_path, ssh_key)

tests/smoke/chameleon/test-chameleon-smoke.py:63:
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

provider_cfg = ProviderTestConfig(name='chameleon', provider_class=<class 'src.cloudmesh.ai.vm.openstack.ChameleonManager.Provider'>, cloud_config={'image': 'CC-Ubuntu24.04', 'flavor': 'm1.small', 'username': 'gregor-chameleon-tacc', 'key_name': 'gvonlaszewski', 'key_path': '~/.ssh/id_rsa.pub'}, running_status='active', stopped_status='stopped', connectivity_strategy='ssh_execute', has_shelve=False, skip_condition=None, custom_verify_key=None)
tmp_path = PosixPath('/private/var/folders/q5/s8_pcggn5f73xnz11zjqrhlw0000gp/T/pytest-of-grey/pytest-162/test_chameleon_smoke0')
ssh_key = ('/private/var/folders/q5/s8_pcggn5f73xnz11zjqrhlw0000gp/T/pytest-of-grey/pytest-162/test_chameleon_smoke0/id_rsa', '/private/var/folders/q5/s8_pcggn5f73xnz11zjqrhlw0000gp/T/pytest-of-grey/pytest-162/test_chameleon_smoke0/id_rsa.pub')

    def run_provider_lifecycle(provider_cfg, tmp_path, ssh_key):
        """Execute the full provider lifecycle test for a given ``provider_cfg``.

        This function contains the original body of ``test_provider_lifecycle``.
        It is factored out so that other test modules (e.g. ``tests/smoke/multipass``)
        can invoke the same logic without triggering the ``@pytest.mark.parametrize``
        collection on the imported function.
        """

        banner(f"Running provider lifecycle for {provider_cfg.name}")
        # Clear previous timers to prevent cross-provider pollution
        StopWatch.clear()

        if provider_cfg.skip_condition and provider_cfg.skip_condition():
            pytest.skip(f"Skip condition met for {provider_cfg.name}")

        priv_key_path, pub_key_path = ssh_key

        # Use the helper function to create config instead of a fixture
        temp_config = create_temp_config(tmp_path, provider_cfg, pub_key_path)
        state = StateManager(temp_config)

        # Register and create provider
        factory.register(provider_cfg.name, provider_cfg.provider_class)
        provider = factory.create(provider_cfg.name, state.config)

        # 1. Provider Level Checks
        if hasattr(provider, "check_requirements"):
            with StopWatch.timer(f"{provider_cfg.name}_check_reqs"):
                assert provider.check_requirements() is True

        banner(f"Provider {provider_cfg.name} requirements check completed")

        banner(f"Provider {provider_cfg.name} images")
        with StopWatch.timer(f"{provider_cfg.name}_get_images"):
            images = provider.get_images()
            assert isinstance(images, list)

        banner(f"Provider {provider_cfg.name} flavors")
        with StopWatch.timer(f"{provider_cfg.name}_get_flavors"):
            flavors = provider.get_flavors()
            assert isinstance(flavors, list)
            assert len(flavors) > 0

        # VM Name generation
        cloud_config = provider.get_cloud_config(provider_cfg.name)
        raw_username = cloud_config.get("username", "user")
        username = raw_username.replace("_", "-")
        vm_name = f"test-{username}-smoke-{uuid.uuid4().hex[:6]}"

        try:
            # 0. Cleanup any stale VM from previous runs
            banner(f"Provider {provider_cfg.name} cleanup of stale VM {vm_name}")
            try:
                provider.delete(vm_name)
            except Exception:
                pass

            # 1. Start VM
            banner(f"Provider {provider_cfg.name} starting VM {vm_name}")
            with StopWatch.timer(f"{provider_cfg.name}_start"):
                print(f"\nStarting VM {vm_name}...")
                provider.start(name=vm_name)

            # Wait for running status
            banner(f"Provider {provider_cfg.name} waiting for VM {vm_name} to reach running status")
            with StopWatch.timer(f"{provider_cfg.name}_wait_running"):
                assert (
                    provider.wait_for_status(
                        vm_name, provider_cfg.running_status, timeout=600
                    )
                    is True
                )

            # 2. Connectivity Check
            banner(f"Provider {provider_cfg.name} connectivity check for VM {vm_name}")
            with StopWatch.timer(f"{provider_cfg.name}_connectivity"):
                if provider_cfg.connectivity_strategy == "run_command":
                    assert verify_connectivity_run_command(provider, vm_name)
                elif provider_cfg.connectivity_strategy == "ssh_execute":
                    assert verify_connectivity_ssh_execute(provider, vm_name, priv_key_path)
                elif provider_cfg.connectivity_strategy == "multipass_exec":
                    assert verify_connectivity_multipass_exec(provider, vm_name)
                else:
                    pytest.fail(
                        f"Unknown connectivity strategy: {provider_cfg.connectivity_strategy}"
                    )

            banner(f"Provider {provider_cfg.name} SSH key management for VM {vm_name}")
            banner(f"Provider {provider_cfg.name} uploading SSH key for VM {vm_name}")
            # 3. SSH Key Management
            with StopWatch.timer(f"{provider_cfg.name}_upload_key"):
                assert provider.upload_key(pub_key_path, "smoke-key", vm_name) is True

            banner(f"Provider {provider_cfg.name} verifying SSH key presence for VM {vm_name}")
            with StopWatch.timer(f"{provider_cfg.name}_verify_key"):
                assert (
                    verify_key_presence(
                        provider,
                        vm_name,
                        pub_key_path,
                        priv_key_path,
                        provider_cfg.connectivity_strategy,
                    )
                    is True
                )

            banner(f"Provider {provider_cfg.name} deleting SSH key for VM {vm_name}")
            with StopWatch.timer(f"{provider_cfg.name}_delete_key"):
                assert provider.delete_key("smoke-key", vm_name) is True

            banner(f"Provider {provider_cfg.name} verifying SSH key deletion for VM {vm_name}")
            with StopWatch.timer(f"{provider_cfg.name}_verify_key_deleted"):
                # We check that the key is NOT present
>               assert not verify_key_presence(
                    provider,
                    vm_name,
                    pub_key_path,
                    priv_key_path,
                    provider_cfg.connectivity_strategy,
                )
E               AssertionError

tests/smoke/lifecycle_unified.py:360: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    stevedore.extension:extension.py:318 Could not load 'v3adfspassword': No module named 'lxml'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3fedkerb': No module named 'requests_kerberos'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3kerberos': No module named 'requests_kerberos'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3oauth1': No module named 'oauthlib'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3samlpassword': No module named 'lxml'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3adfspassword': No module named 'lxml'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3fedkerb': No module named 'requests_kerberos'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3kerberos': No module named 'requests_kerberos'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3oauth1': No module named 'oauthlib'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3samlpassword': No module named 'lxml'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3adfspassword': No module named 'lxml'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3fedkerb': No module named 'requests_kerberos'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3kerberos': No module named 'requests_kerberos'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3oauth1': No module named 'oauthlib'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3samlpassword': No module named 'lxml'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3adfspassword': No module named 'lxml'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3fedkerb': No module named 'requests_kerberos'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3kerberos': No module named 'requests_kerberos'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3oauth1': No module named 'oauthlib'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3samlpassword': No module named 'lxml'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3adfspassword': No module named 'lxml'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3fedkerb': No module named 'requests_kerberos'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3kerberos': No module named 'requests_kerberos'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3oauth1': No module named 'oauthlib'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3samlpassword': No module named 'lxml'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3adfspassword': No module named 'lxml'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3fedkerb': No module named 'requests_kerberos'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3kerberos': No module named 'requests_kerberos'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3oauth1': No module named 'oauthlib'
ERROR    stevedore.extension:extension.py:318 Could not load 'v3samlpassword': No module named 'lxml'
ERROR    cloudmesh:ChameleonManager.py:1545 CHI release_floating_ip failed for test-gregor-chameleon-tacc-smoke-a0cbe5: NotFoundException: 404: Client Error for url: https://kvm.tacc.chameleoncloud.org:8774/v2.1/servers/ef9b67a7-0350-4a09-829c-10fa5dcb3bcb/action, The resource could not be found.
INFO     cloudmesh:CloudBaseManager.py:214 Waiting for VM test-gregor-chameleon-tacc-smoke-3f9b25 to reach status active...
INFO     cloudmesh:CloudBaseManager.py:224 VM test-gregor-chameleon-tacc-smoke-3f9b25 reached status active.
=============================== warnings summary ===============================
tests/smoke/chameleon/test-chameleon-smoke.py::test_chameleon_smoke
  /Users/grey/work/cloudmesh-ai-cm-11-23-2026/cloudmesh-ai-vm/.venv/lib/python3.15/site-packages/bqscales/traits.py:56: DeprecationWarning: metadata {'args': (None,)} was set from the constructor. With traitlets 4.1, metadata should be set using the .tag() method, e.g., Int().tag(key1='value1', key2='value2')
    super(Date, self).__init__(args=args, **kwargs)

tests/smoke/chameleon/test-chameleon-smoke.py::test_chameleon_smoke
tests/smoke/chameleon/test-chameleon-smoke.py::test_chameleon_smoke
  /Users/grey/work/cloudmesh-ai-cm-11-23-2026/cloudmesh-ai-vm/.venv/lib/python3.15/site-packages/openstack/config/cloud_region.py:400: RemovedInSDK60Warning: Support for InfluxDB requires the influxdb library which only supports InfluxDB 1.x and is deprecated. As a result, influxdb is also deprecated and will be removed in a future release.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ============================
FAILED tests/smoke/chameleon/test-chameleon-smoke.py::test_chameleon_smoke - AssertionError
=================== 1 failed, 3 warnings in 87.14s (0:01:27) ===================
