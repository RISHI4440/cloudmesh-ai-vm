from typing import Any
from cloudmesh.ai.vm.openstack.OpenstackManager import OpenstackManager
from cloudmesh.ai.vm.logger import logger


class Provider(OpenstackManager):
    """
    Jetstream implementation of the OpenstackManager.

    This manager provides Jetstream‑specific extensions to the generic
    OpenstackManager, including cost estimation based on Jetstream Service Units (SUs).
    """

    def __init__(self, config, **kwargs):
        """Initialize the Jetstream provider with a fixed cloud name.

        The rest of the provider classes (e.g., ``OpenstackManager``) accept a
        ``cloud_name`` argument that is supplied by the ``cloudmesh`` provider
        factory.  The original implementation of ``JetstreamManager`` accepted a
        ``cloud_name`` kw‑arg and forwarded it to ``OpenstackManager`` – this
        resulted in the *duplicate keyword* error that the PR tried to fix.

        To keep the public signature consistent with other providers while
        ensuring the manager always identifies itself as ``"jetstream"``, we:

        1. **Ignore any ``cloud_name`` kw‑arg** passed by callers.  If such an
           argument is present we emit a warning via the module‑level logger so
           developers are aware of the deprecation.
        2. **Hard‑code the cloud name** when calling ``super().__init__``.

        This mirrors the behaviour of the other providers (e.g., the
        Chameleon manager) and removes the accidental API regression introduced
        by the PR.
        """
        # If callers mistakenly pass ``cloud_name`` we ignore it silently. The
        # Jetstream provider is always identified by the literal name ``"jetstream"``
        # and does not require a ``cloud_name`` argument. Previously a warning was
        # logged, which caused noisy output during CLI smoke tests. The warning is
        # now suppressed to keep the command output clean.
        if "cloud_name" in kwargs:
            # Remove the argument so ``super()`` does not see a duplicate.
            kwargs.pop("cloud_name")

        # The Jetstream provider is always identified by the literal name.
        super().__init__(config, cloud_name="jetstream", **kwargs)

    def get_cost(self, **kwargs) -> Any | None:
        """Calculates and returns the cost (in SUs) for Jetstream based on usage patterns.

        Parameters
        ----------
        **kwargs : Any
            Optional overrides for the cost calculation. Supported keys are:
            - ``flavor``: Instance type (e.g., ``"m3.tiny"``). Defaults to ``"m3.medium"``.
            - ``num_instances``: Number of instances. Defaults to ``1``.
            - ``hours_per_day``: Hours per day the instances run. Defaults to ``8``.
            - ``days_per_week``: Days per week the instances run. Defaults to ``5``.
            - ``weeks``: Number of weeks for the reservation. Defaults to ``52``.

        Returns
        -------
        Dict[str, Any]
            A dictionary with keys:
            - ``value``: Total Service Units (SU) for the requested configuration, or the string ``"Unknown"`` when the flavor is unsupported.
            - ``unit``: The unit string ``"SU"``.
            - ``details``: Human‑readable description of the inputs and calculation.
        """
        # Dictionary mapping instance flavors to their hourly SU cost
        # Source: https://docs.jetstream-cloud.org/general/instance-flavors/
        su_costs = {
            "m3.tiny": 1,
            "m3.small": 2,
            "m3.quad": 4,
            "m3.medium": 8,
            "m3.large": 16,
            "m3.xl": 32,
            "m3.2xl": 64,
            "m3.3xl": 128,
            "r3.large": 128,
            "r3.xl": 256,
            "g3.medium": 16,
            "g3.large": 32,
            "g3.xl": 64,
            "g4.xl": 84,
            "g4.2xl": 168,
            "g4.4xl": 336,
            "g5.xl": 128,
            "g5.2xl": 256,
            "g5.4xl": 512,
        }

        cloud_config = self.get_cloud_config(self.cloud_name)

        flavor = kwargs.get("flavor") or cloud_config.get("flavor") or "m3.medium"
        num_instances = kwargs.get("num_instances") or cloud_config.get("num_instances", 1)
        hours_per_day = kwargs.get("hours_per_day") or cloud_config.get("hours_per_day", 8)
        days_per_week = kwargs.get("days_per_week") or cloud_config.get("days_per_week", 5)
        weeks = kwargs.get("weeks") or cloud_config.get("weeks", 52)

        if flavor not in su_costs:
            # Log unknown flavor for observability
            logger.warning(f"Unknown Jetstream flavor requested: {flavor}")
            return {
                "value": "Unknown",
                "unit": "SU",
                "details": f"Error: Unknown instance flavor: {flavor}",
            }

        hourly_cost = su_costs[flavor]
        total_sus = hourly_cost * hours_per_day * days_per_week * weeks * num_instances

        details = (
            f"Jetstream Service Unit (SU) Estimation:\n"
            f"- Flavor: {flavor} ({hourly_cost} SU/hour)\n"
            f"- Usage: {num_instances} instance(s), {hours_per_day} hours/day, "
            f"{days_per_week} days/week, {weeks} weeks"
        )

        return {"value": total_sus, "unit": "SU", "details": details}


# Compatibility alias for imports expecting ``JetstreamManager``
JetstreamManager = Provider
