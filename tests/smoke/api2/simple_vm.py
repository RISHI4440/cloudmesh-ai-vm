# The original imports were unused and have been removed to satisfy linting.


class SimpleVM:
    """Helper object exposing a compact API for the smoke‑API2 tests.

    It bundles the provider instance, its configuration, the SSH key paths and the VM name.
    All Phase‑A … Phase‑E operations are provided as thin wrapper methods.
    """

    def __init__(self, provider, cfg, pub_key, priv_key, vm_name):
        self.provider = provider
        self.cfg = cfg
        self.pub_key = pub_key
        self.priv_key = priv_key
        self.vm_name = vm_name

    # ---------------------------------------------------------------------
    # Phase‑A helpers
    # ---------------------------------------------------------------------
    def check_requirements(self):
        if hasattr(self.provider, "check_requirements"):
            return self.provider.check_requirements()
        return True

    def get_images(self):
        return self.provider.get_images()

    def get_flavors(self):
        return self.provider.get_flavors()

    def get_security_groups(self):
        return self.provider.get_security_groups()

    def get_provider_info(self):
        return self.provider.get_provider_info()

    # ---------------------------------------------------------------------
    # Phase‑B – ensure the VM is running
    # ---------------------------------------------------------------------
    def ensure_running(self):
        """Ensure the VM is in the provider's *running* state without creating a duplicate.

        The original implementation unconditionally called ``provider.start`` which
        creates a new VM on providers such as OpenStack.  When ``ensure_running``
        was invoked on a VM that already existed (e.g., the ``simple_vm`` fixture
        created it), the provider would launch a second instance with the same name,
        leading to duplicate VMs.

        The revised logic:
        1️⃣  Check ``provider.exists`` – if the VM exists, verify its status.
        2️⃣  If it is already running (matches ``cfg.running_status``), return ``True``.
        3️⃣  If the VM exists but is not running, defer to ``provider.start`` which
            on many providers is a no‑op for an existing stopped VM (or will raise –
            we catch and ignore the error).
        4️⃣  If the VM does not exist, start it.
        Finally, wait for the expected running state.
        """
        try:
            if self.provider.exists(self.vm_name):
                # Verify current status – if already running we are done.
                if self.provider.wait_for_status(self.vm_name, self.cfg.running_status, timeout=60):
                    return True
                # Exists but not running – attempt to start (may raise if provider
                # does not support start on an existing VM; ignore such errors).
                self.provider.start(name=self.vm_name)
            else:
                # VM does not exist – create it.
                self.provider.start(name=self.vm_name)
        except Exception:
            # ``start`` may raise if the VM is already running or the provider
            # does not support starting an existing VM.  Ignoring the exception
            # preserves idempotence.
            pass
        # Wait for the VM to reach the running status.
        return self.provider.wait_for_status(self.vm_name, self.cfg.running_status, timeout=120 if self.cfg.name == "jetstream" else 600)

    # ---------------------------------------------------------------------
    # Phase‑C – SSH‑key management
    # ---------------------------------------------------------------------
    def upload_key(self, name="smoke-key"):
        from pathlib import Path
        import subprocess

        if self.cfg.name == "jetstream":
            key_dir = Path.home() / ".cloudmesh" / "api2-keys"
            key_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
            private_key = key_dir / self.vm_name
            public_key = private_key.with_suffix(".pub")

            if not public_key.exists():
                subprocess.run(
                    ["ssh-keygen", "-t", "ed25519", "-f",
                     str(private_key), "-N", "", "-C", self.vm_name],
                    check=True,
                )
            return self.provider.upload_key(
                str(public_key), name, self.vm_name
            )

        return self.provider.upload_key(self.pub_key, name, self.vm_name)

    def verify_key(self, name="smoke-key"):
        from ..lifecycle_unified import verify_key_presence

        return verify_key_presence(
            self.provider,
            self.vm_name,
            self.pub_key,
            self.priv_key,
            self.cfg.connectivity_strategy,
            key_name=name,
        )

    def delete_key(self, name="smoke-key"):
        return self.provider.delete_key(name, self.vm_name)

    # ---------------------------------------------------------------------
    # Phase‑D – shelve / unshelve (if supported)
    # ---------------------------------------------------------------------
    def shelve(self):
        return self.provider.shelve(self.vm_name)

    def unshelve(self):
        return self.provider.unshelve(self.vm_name)

    # ---------------------------------------------------------------------
    # Phase‑E – stop and delete the VM
    # ---------------------------------------------------------------------
    def stop(self):
        return self.provider.stop(self.vm_name)

    def delete(self):
        return self.provider.delete(self.vm_name)
