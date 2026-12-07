# flake8: noqa
"""Tests for the ``list_regions`` method of ``ChameleonManager``.

These tests are isolated in their own module to keep the test suite small and
readable.  The common ``provider`` fixture is provided by ``tests/unit/chameleon/
conftest.py``.
"""

# The pytest import was unused; removed to satisfy linting.
from unittest.mock import patch


def test_list_regions(provider):
    """Verify that ``list_regions`` returns a list with the expected entries."""
    with patch("cloudmesh.ai.vm.openstack.ChameleonManager.chi") as mock_chi:
        mock_chi.context.list_sites.return_value = {
            "kvm@tacc": {"description": "TACC KVM site", "status": "active"},
            "kvm@clemson": {"description": "Clemson KVM site", "status": "active"},
        }

        regions = provider.list_regions()

        assert isinstance(regions, list)
        tacc_region = next(r for r in regions if r["name"] == "kvm@tacc")
        assert tacc_region["description"] == "TACC KVM site"
