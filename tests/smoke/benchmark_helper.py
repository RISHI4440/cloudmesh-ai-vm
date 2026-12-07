"""Utility helpers for generating benchmark files for smoke tests.

This module provides two public helpers:

* ``create_benchmark_payload`` – builds a JSON‑serialisable dictionary that
  contains experiment metadata and system information.  It is used by the
  ``save_benchmark`` function to produce the JSON side‑car of the benchmark.

* ``save_benchmark`` – writes a human‑readable ``.txt`` file containing a
  pretty‑printed table of all recorded timers (via ``StopWatch``) and also
  writes the JSON payload to a ``json`` sub‑directory.  The implementation
  formats the timer table dynamically to avoid column mis‑alignment when timer
  names exceed the original fixed width of 30 characters.

Both helpers are deliberately lightweight and have no side‑effects other than
writing files, making them safe to import from test fixtures.
"""

from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
from contextlib import redirect_stdout
from datetime import datetime
from io import StringIO

import yaml
from cloudmesh.ai.common.stopwatch import StopWatch
from cloudmesh.ai.common.sys import systeminfo

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def get_git_info() -> tuple[str, dict[str, str]]:
    """Return a short git description and a dictionary with ``branch``/``commit``.

    The function falls back gracefully if ``git`` is not available or the
    repository is not a git repo.
    """
    try:
        branch = subprocess.check_output(["git", "rev-parse", "--abbrev-ref", "HEAD"], text=True).strip()
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        git_info = f"Branch: {branch}\nCommit: {commit}"
        git_data = {"branch": branch, "commit": commit}
    except Exception:
        git_info = "Git info unavailable"
        git_data = {}
    return git_info, git_data


def get_results_username(config_path: str | None = None) -> str:
    """Determine the username for result filenames.

    Only the global ``~/.config/cloudmesh/clouds.yaml`` configuration is used.
    If the ``username`` key is missing a ``RuntimeError`` is raised.
    """
    global_config_path = os.path.expanduser("~/.config/cloudmesh/clouds.yaml")
    try:
        if os.path.exists(global_config_path):
            with open(global_config_path, "r") as cf:
                config = yaml.safe_load(cf)
                if config and isinstance(config, dict):
                    username = config.get("username")
                    if username:
                        return username.replace("cloudmesh-", "")
    except Exception:
        pass

    raise RuntimeError(
        "Username is missing from the global configuration file ~/.config/cloudmesh/clouds.yaml. "
        "Please set the 'username' field in the YAML file to run benchmarks."
    )


def create_benchmark_payload(benchmark_name: str, user: str = "gregor") -> dict:
    """Create a JSON payload describing the benchmark environment.

    The payload includes experiment metadata (benchmark name, timestamp, user,
    git branch/commit) and a snapshot of the system information.  It mirrors the
    format used by the original Cloudmesh benchmark helper.
    """
    # Gather git information – not included directly in the payload but useful
    # for debugging; we keep the call for side‑effects like potential errors.
    _git_info, git_data = get_git_info()

    experiment_data = {
        "benchmark": benchmark_name,
        "date": datetime.now().isoformat(),
        "user": user,
        "branch": git_data.get("branch", "unknown-branch"),
        "commit": git_data.get("commit", "unknown-commit"),
    }

    system_data = {
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "node": platform.node(),
            "platform_version": (platform.mac_ver()[0] if platform.system() == "Darwin" else platform.version()),
            "sys_platform": sys.platform,
            "python": sys.version,
            "python_version": platform.python_version(),
            "python_pip": getattr(sys, "pypy_version_info", None),
        }
    }

    # The original implementation collected timer information here but never used
    # it in the JSON payload.  Keeping the behaviour unchanged for compatibility.
    # If needed in the future this can be expanded to include a ``timers`` field.

    return {"experiment": experiment_data, "system": system_data}


def _format_benchmark_output(username: str) -> str:
    """Generate the full benchmark text block.

    The function captures system information via ``systeminfo`` and prints a
    neatly aligned table of all timers recorded by ``StopWatch``.  It returns the
    concatenated string which can be written to the ``.txt`` benchmark file.
    """
    f = StringIO()
    with redirect_stdout(f):
        # System information includes the username for consistency with other
        # benchmark files.
        import yaml  # Local import to avoid polluting module namespace.

        print(yaml.dump(systeminfo(user=username), default_flow_style=False))

        # Custom formatted timer table – column widths are calculated based on
        # the actual data to avoid the mis‑alignment issue for long timer names.
        # Compute column widths for timer name, status, and elapsed time.
        # ``timers`` holds the raw stopwatch keys.  For the output we want a
        # human‑readable version (underscores → spaces, title‑cased) to improve
        # readability.  ``pretty_names`` maps the raw key to its formatted
        # representation.
        timers = StopWatch.keys()
        pretty_names = {t: t.replace("_", " ").title() for t in timers}
        # ``pretty_names`` may be empty if no timers were recorded (e.g., when a
        # provider test is skipped).  ``max`` on an empty sequence raises ``ValueError``.
        # We guard against this by falling back to the header column length.
        if pretty_names:
            timer_width = max(len(name) for name in pretty_names.values())
        else:
            timer_width = len("Timer")
        timer_width = max(timer_width, len("Timer"))
        status_width = max(len("Status"), len("unknown"))
        time_strings = [f"{StopWatch.get(t, 3)}" for t in timers]
        time_width = max(len(s) for s in time_strings + ["Time (s)"])

        # Header (Timer, Status, Time, Msg) – deliberately omitting the Sum column.
        header = f"{'Timer':<{timer_width}} " f"{'Status':<{status_width}} " f"{'Time (s)':<{time_width}} Msg"
        # Use the exact header length for the separator for a clean underline.
        separator = "-" * len(header)
        print("--- Benchmark Results (Current Thread) ...")
        print(header)
        print(separator)
        for t in timers:
            status = StopWatch.get_status(t)
            status_str = "ok" if status is True else ("failed" if status is False else "unknown")
            msg = StopWatch.get_message(t) or ""
            pretty = pretty_names[t]
            print(
                f"{pretty:<{timer_width}} "
                f"{status_str:<{status_width}} "
                f"{StopWatch.get(t, 3):<{time_width}} {msg}"
            )
    return f.getvalue()


def save_benchmark(tag: str, config_path: str) -> None:
    """Persist benchmark information to the shared results repository.

    * ``tag`` – identifier used in the filename (e.g. ``multipass-api``).
    * ``config_path`` – path to the temporary configuration used for the test;
      only required to locate the username via :func:`get_results_username`.
    """
    # Resolve the username for the result directory.
    username = get_results_username(config_path)

    # Build the benchmark output text (system info + timer table).
    benchmark_output = _format_benchmark_output(username)

    # Gather git information for the header and filename suffix.
    git_info, git_data = get_git_info()

    # Timestamp information used in filenames.
    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d %H:%M:%S")
    date_short = now.strftime("%Y-%m-%d")
    time_short = now.strftime("%H-%M")

    # Determine the repository root (two directories up from this file's location).
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    repo_root = os.path.abspath(os.path.join(base_dir, "..", "cloudmesh-ai-vm-results"))
    if not os.path.exists(repo_root):
        raise RuntimeError(
            f"Results repository not found at {repo_root}. "
            "Please check it out via SSH: "
            "git clone git@github.com:cloudmesh/cloudmesh-ai-vm-results.git .."
        )

    # Create the output directories.
    results_dir = os.path.join(repo_root, username, "smoke")
    os.makedirs(results_dir, exist_ok=True)
    json_dir = os.path.join(results_dir, "json")
    os.makedirs(json_dir, exist_ok=True)

    # Normalise the tag and git branch to be filesystem‑safe.
    safe_tag = tag.replace(" ", "-").replace("/", "-").replace(":", "-")
    raw_branch = git_data.get("branch", "unknown")
    safe_branch = raw_branch.replace(" ", "-").replace("/", "-").replace(":", "-")
    filename_base = f"{safe_tag}-{username}-{safe_branch}-{date_short}--{time_short}".lower()

    # Write the human‑readable text file.
    txt_path = os.path.join(results_dir, f"{filename_base}.txt")
    with open(txt_path, "w") as tf:
        tf.write(f"Benchmark: {tag}\n")
        tf.write(f"Date: {date_str}\n")
        tf.write(f"User: {username}\n")
        tf.write(f"{git_info}\n")
        tf.write("-" * 40 + "\n")
        tf.write(benchmark_output)

    # Write the JSON side‑car.
    json_path = os.path.join(json_dir, f"{filename_base}.json")
    results_data = create_benchmark_payload(benchmark_name=tag, user=username)
    with open(json_path, "w") as jf:
        json.dump(results_data, jf, indent=4)

    print(f"Benchmark saved to {txt_path} and {json_path}")
