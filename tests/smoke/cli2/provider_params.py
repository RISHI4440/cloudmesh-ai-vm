"""Provider configuration defaults for the ``cli2`` smoke‑test suite.

Each entry supplies the *minimal* configuration needed for the Cloudmesh CLI
to start a VM on the corresponding backend.  The ``has_*`` boolean flags are
used by the optional‑phase tests (key‑management, shelve, security‑group) to
decide whether to run or skip those steps.

If you add a new provider to the repository, simply extend this dictionary –
the test suite will automatically pick it up.
"""

PROVIDER_DEFAULTS = {
    "chameleon": {
        "image": "ubuntu-22.04",
        "flavor": "m1.small",
        "key_path": "~/.ssh/id_rsa",
        "has_key": True,
        "has_shelve": True,
        "has_security_groups": True,
    },
    "multipass": {
        "template": "ubuntu",
        "has_key": False,
        "has_shelve": False,
        "has_security_groups": False,
    },
    "lima": {
        "template": "ubuntu",
        "has_key": False,
        "has_shelve": False,
        "has_security_groups": False,
    },
    "vbox": {
        "image": "ubuntu-22.04",
        "has_key": False,
        "has_shelve": False,
        "has_security_groups": False,
    },
    "docker": {
        "image": "ubuntu:22.04",
        "has_key": False,
        "has_shelve": False,
        "has_security_groups": False,
    },
    "jetstream": {
        "image": "ubuntu-22.04",
        "flavor": "m1.small",
        "key_path": "~/.ssh/id_rsa",
        "has_key": True,
        "has_shelve": True,
        "has_security_groups": True,
    },
    "wsl2": {
        "image": "Ubuntu-22.04",
        "has_key": False,
        "has_shelve": False,
        "has_security_groups": False,
    },
}

# Convenience list used by ``@pytest.mark.parametrize`` in the test modules.
ALL_PROVIDERS = list(PROVIDER_DEFAULTS.keys())
