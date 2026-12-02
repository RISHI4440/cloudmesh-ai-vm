import click

from cloudmesh.ai.command._shared.context import (
    console,
    get_active_provider,
    vm_options,
    CONFIG_PATH,
)
from cloudmesh.ai.command._shared.providers_utils import register_providers
from cloudmesh.ai.vm.diagnostics.config_validator import run_all_config_checks
# Import the new configuration validation helper
from cloudmesh.ai.vm.diagnostics.config_validator import run_all_config_checks
# Import the specific exception used to signal optional features are not supported
from cloudmesh.ai.vm.exceptions import ProviderFeatureNotSupported
import json
import os
from pathlib import Path
import re
from packaging.version import parse as parse_version
import importlib.metadata as importlib_metadata

# NOTE:
# -----
# The original implementation imported the local provider classes (Wsl2Provider,
# LimaProvider, MultipassProvider) at module import time.  Importing those classes
# pulls in ``cloudmesh.ai.vm.LocalBaseManager`` which in turn imports
# ``CloudBaseManager``. ``CloudBaseManager`` imports ``providers_utils`` – a module
# that also imports ``cloudmesh.ai.vm.providers``.  During the initial CLI
# loading sequence (`cloudmesh.ai.command.vm`), this created a circular import
# where ``CloudBaseManager`` was only partially initialised when the provider
# imports attempted to resolve it, resulting in the error:
#
# ``ImportError: cannot import name 'CloudBaseManager' from partially initialized module``
#
# To break the cycle we defer the provider imports until the ``doctor`` command
# is actually invoked.  This lazy import strategy ensures the command can be
# imported safely during test collection, while preserving the original version
#‑checking functionality for runtime use.

def _load_local_providers():
    """Import and return the local provider classes used for version checks.

    The function is called inside the ``doctor`` command implementation, ensuring
    that the heavy provider imports happen only when needed (e.g., when a user
    runs ``cmx vm doctor``).  It returns a tuple ``(Wsl2Provider, LimaProvider,
    MultipassProvider)``.
    """
    from cloudmesh.ai.vm.local.Wsl2Manager import Provider as Wsl2Provider
    from cloudmesh.ai.vm.local.LimaManager import Provider as LimaProvider
    from cloudmesh.ai.vm.local.MultipassManager import Provider as MultipassProvider
    return Wsl2Provider, LimaProvider, MultipassProvider


def _format_validation_result(result):
    """
    Convert provider.validate_config() output into a doctor status.

    Returns:
        tuple[str, str]: status and human-readable details.
    """
    if result is None or result == {}:
        return "PASS", "No configuration problems detected."

    if isinstance(result, bool):
        if result:
            return "PASS", "Configuration is valid."
        return "FAIL", "Configuration validation failed."

    if isinstance(result, dict):
        errors = result.get("errors", [])
        warnings = result.get("warnings", [])

        if errors:
            if isinstance(errors, (list, tuple)):
                details = "; ".join(str(item) for item in errors)
            else:
                details = str(errors)
            return "FAIL", details

        if warnings:
            if isinstance(warnings, (list, tuple)):
                details = "; ".join(str(item) for item in warnings)
            else:
                details = str(warnings)
            return "WARN", details

        # Some providers may return a dictionary with other validation
        # categories instead of explicit "errors" / "warnings".
        remaining = []
        for key, value in result.items():
            if value:
                if isinstance(value, (list, tuple)):
                    remaining.extend(
                        f"{key}: {item}" for item in value
                    )
                else:
                    remaining.append(f"{key}: {value}")

        if remaining:
            return "WARN", "; ".join(remaining)

        return "PASS", "No configuration problems detected."

    return "WARN", f"Unexpected validation result: {result}"


def _status_label(status):
    """Return a Rich-formatted status label."""
    styles = {
        "PASS": "[bold green]PASS[/bold green]",
        "FAIL": "[bold red]FAIL[/bold red]",
        "WARN": "[bold yellow]WARN[/bold yellow]",
        "SKIP": "[dim]SKIP[/dim]",
    }
    return styles.get(status, status)


@click.command()
@click.option(
    "--strict",
    is_flag=True,
    help="Exit with a non-zero status when a doctor check fails.",
)
@click.option(
    "--config",
    is_flag=True,
    help="Run exhaustive configuration validation (replicates smoke test).",
)
@click.option(
    "--json",
    "json_output",
    is_flag=True,
    help="Output the doctor result as a JSON document instead of a table.",
)
@click.pass_context
@vm_options
def doctor(
    ctx: click.Context,
    strict: bool = False,
    config: bool = False,
    json_output: bool = False,
    **kwargs,
 ) -> None:
    """
    Diagnose the active VM provider without modifying any VM resources.

    Checks provider resolution, local requirements, configuration, and
    provider information.
    """
    # Load the provider classes lazily to avoid circular imports during module import.
    Wsl2Provider, LimaProvider, MultipassProvider = _load_local_providers()

    rows = []
    failures = 0
    warnings = 0
    # Default to True; will be updated by the requirements check if present.
    requirements_ok = True
    # 1. Resolve provider
    provider = get_active_provider(ctx)
    cloud_name = getattr(provider, "cloud_name", "unknown")
    rows.append(
        [
            "Provider",
            _status_label("PASS"),
            f"Resolved provider: {cloud_name}",
        ]
    )

    # 1b. Configuration file existence check
    if os.path.isfile(CONFIG_PATH):
        details = f"Found configuration file: {CONFIG_PATH.strip()}".replace("\n", " ")
        rows.append(
            [
                "Configuration File",
                _status_label("PASS"),
                details,
            ]
        )
    else:
        details = f"Configuration file not found: {CONFIG_PATH.strip()}".replace("\n", " ")
        rows.append(
            [
                "Configuration File",
                _status_label("WARN"),
                details,
            ]
        )
        warnings += 1

    # 1c. Tool version information
    try:
        version_path = Path(__file__).parents[5] / "VERSION"
        version = version_path.read_text().strip()
    except Exception:
        version = "unknown"
    rows.append(
        [
            "Tool Version",
            _status_label("PASS"),
            version,
        ]
    )

    # -------------------------------------------------------------------
    # 1d. Minimum version checks for essential local tools
    # -------------------------------------------------------------------
    # Define the minimal acceptable versions (as of today, 2026‑11‑23).
    MIN_VERSIONS = {
        "WSL2": "3.0.5",
        "Lima": "2.3.0",
        "Multipass": "1.17.2",
        "Libcloud": "3.9.1",
    }

    def _extract_version(text: str) -> str:
        """Extract the first ``X.Y.Z`` style version from a string.

        If no version number is found the original text is returned unchanged.
        """
        match = re.search(r"\d+(?:\.\d+)+", text)
        return match.group(0) if match else text

    # Helper that records a check result and updates counters.
    def _record_version_check(name: str, installed_raw: str) -> None:
        """Compare *installed_raw* against the required minimum and add a row.

        ``installed_raw`` may be a full string (e.g. ``"Multipass 1.17.2"``) – the
        actual version number is extracted before comparison.
        """
        nonlocal failures, warnings
        min_version = MIN_VERSIONS.get(name)
        installed_version = _extract_version(installed_raw)
        if installed_version.lower() == "unknown" or installed_version == "":
            status = "SKIP"
            details = f"{name} not installed or version unknown"
        else:
            try:
                if parse_version(installed_version) >= parse_version(min_version):
                    status = "PASS"
                    details = f"{name} version {installed_version} meets minimum {min_version}"
                else:
                    status = "FAIL"
                    details = f"{name} version {installed_version} is older than required {min_version}"
            except Exception:
                status = "FAIL"
                details = f"Unable to parse version for {name}: {installed_version}"
        rows.append([f"{name} Version", _status_label(status), details])
        if status == "FAIL":
            failures += 1
        elif status == "WARN":
            warnings += 1

    # --- WSL2 version ---------------------------------------------------
    try:
        wsl_provider = Wsl2Provider({}, console=console)
        wsl_versions = wsl_provider.version
        wsl_version_str = wsl_versions[0] if wsl_versions else "Unknown"
    except Exception:
        wsl_version_str = "Unknown"
    _record_version_check("WSL2", wsl_version_str)

    # --- Lima (limactl) version ----------------------------------------
    try:
        lima_provider = LimaProvider({})
        lima_versions = lima_provider.version
        lima_version_str = lima_versions[0] if lima_versions else "Unknown"
    except Exception:
        lima_version_str = "Unknown"
    _record_version_check("Lima", lima_version_str)

    # --- Multipass version ---------------------------------------------
    try:
        multipass_provider = MultipassProvider({})
        multipass_versions = multipass_provider.version
        multipass_version_str = multipass_versions[0] if multipass_versions else "Unknown"
    except Exception:
        multipass_version_str = "Unknown"
    _record_version_check("Multipass", multipass_version_str)

    # --- Libcloud version -----------------------------------------------
    try:
        libcloud_version_raw = importlib_metadata.version("apache-libcloud")
    except Exception:
        libcloud_version_raw = "Unknown"
    _record_version_check("Libcloud", libcloud_version_raw)

    # 2. Check provider requirements
    if hasattr(provider, "check_requirements"):
        try:
            requirements_ok = provider.check_requirements()
            if requirements_ok:
                rows.append(
                    [
                        "Requirements",
                        _status_label("PASS"),
                        "Required provider tools are available.",
                    ]
                )
            else:
                failures += 1
                rows.append(
                    [
                        "Requirements",
                        _status_label("FAIL"),
                        "One or more required provider tools are unavailable.",
                    ]
                )
        except ProviderFeatureNotSupported as e:
            warnings += 1
            rows.append(
                [
                    "Requirements",
                    _status_label("SKIP"),
                    f"{e.message}",
                ]
            )
            requirements_ok = None
        except Exception as e:
            failures += 1
            rows.append(
                [
                    "Requirements",
                    _status_label("FAIL"),
                    f"{type(e).__name__}: {e}",
                ]
            )
            requirements_ok = False
    else:
        # Provider does not implement a requirements check – treat as SKIP.
        warnings += 1
        rows.append(
            [
                "Requirements",
                _status_label("SKIP"),
                "Provider does not implement check_requirements().",
            ]
        )
        requirements_ok = None

    # 3. Validate provider configuration
    if hasattr(provider, "validate_config"):
        try:
            validation = provider.validate_config()
            status, details = _format_validation_result(validation)

            if status == "FAIL":
                failures += 1
            elif status == "WARN":
                warnings += 1

            rows.append(
                [
                    "Configuration",
                    _status_label(status),
                    details,
                ]
            )
        except Exception as exc:
            failures += 1
            rows.append(
                [
                    "Configuration",
                    _status_label("FAIL"),
                    f"{type(exc).__name__}: {exc}",
                ]
            )
    else:
        warnings += 1
        rows.append(
            [
                "Configuration",
                _status_label("SKIP"),
                "Provider does not implement validate_config().",
            ]
        )

    # 4. Retrieve provider information.
    # Skip runtime provider queries if required local tools are unavailable.
    if requirements_ok is False:
        warnings += 1
        rows.append(
            [
                "Provider Info",
                _status_label("SKIP"),
                "Skipped because provider requirements are unavailable.",
            ]
        )

    elif hasattr(provider, "get_provider_info"):
        try:
            info = provider.get_provider_info()

            if info:
                rows.append(
                    [
                        "Provider Info",
                        _status_label("PASS"),
                        "Provider information retrieved successfully.",
                    ]
                )
            else:
                warnings += 1
                rows.append(
                    [
                        "Provider Info",
                        _status_label("WARN"),
                        "Provider returned no diagnostic information.",
                    ]
                )

        except ProviderFeatureNotSupported as e:
            # Optional feature not available – treat it as a skipped check.
            rows.append(
                [
                    "Provider Info",
                    _status_label("SKIP"),
                    f"{e.message}",
                ]
            )
        except Exception as exc:
            failures += 1
            rows.append(
                [
                    "Provider Info",
                    _status_label("FAIL"),
                    f"{type(exc).__name__}: {exc}",
                ]
            )

    else:
        warnings += 1
        rows.append(
            [
                "Provider Info",
                _status_label("SKIP"),
                "Provider does not implement get_provider_info().",
            ]
        )

    # -------------------------------------------------------------------
    # Optional exhaustive configuration validation (full_config flag).
    # -------------------------------------------------------------------
    if config:
        all_checks = run_all_config_checks()
        for section, checks in all_checks.items():
            for check_name, (status, details) in checks.items():
                # Row label combines the section and the individual check name
                row_label = f"{section}: {check_name}"
                rows.append([row_label, _status_label(status), details])
                if status == "FAIL":
                    failures += 1
                elif status == "WARN":
                    warnings += 1

    # Reorder rows to match expected order: Provider, Configuration File, Tool Version, Requirements, Configuration, Provider Info
    desired_order = {
        "Provider": 0,
        "Configuration File": 1,
        "Tool Version": 2,
        "Requirements": 3,
        "Configuration": 4,
        "Provider Info": 5,
    }
    rows.sort(key=lambda r: desired_order.get(r[0], 99))

    # If JSON output requested, emit a JSON document and exit early.
    if json_output:
        # Build a simple serialisable structure. We keep the status string as‑is (it may contain Rich markup).
        json_output = {
            "cloud": cloud_name,
            "failures": failures,
            "warnings": warnings,
            "checks": [
                {
                    "check": r[0],
                    "status": r[1],
                    # Ensure the details string does not contain raw newlines, which break JSON parsing.
                    "details": r[2].replace("\n", " ").replace("\r", " ")
                    if isinstance(r[2], str)
                    else r[2],
                }
                for r in rows
            ],
        }
        # Use a plain ``print`` to avoid Rich's automatic line‑wrapping, which would insert
        # stray newlines into the JSON output and break ``json.loads``.
        print(json.dumps(json_output, indent=2))
        if strict and failures:
            ctx.exit(1)
        return

    render_table(
        f"VM Doctor: {cloud_name}",
        ["Check", "Status", "Details"],
        rows,
    )

    if failures:
        console.print(
            f"\n[bold red]Doctor result: NEEDS ATTENTION[/bold red] "
            f"({failures} failed, {warnings} warning(s))"
        )
    elif warnings:
        console.print(
            f"\n[bold yellow]Doctor result: HEALTHY WITH WARNINGS[/bold yellow] "
            f"({warnings} warning(s))"
        )
    else:
        console.print(
            "\n[bold green]Doctor result: HEALTHY[/bold green]"
        )

    if strict and failures:
        ctx.exit(1)


# Required by the recursive VM command loader.
cmd = doctor
