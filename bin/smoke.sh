#!/usr/bin/env bash
set -e

# ---------------------------------------------------------------------------
# Smoke test script for Cloudmesh AI VM.
#
# By default (no arguments) the script runs the smoke test for all known
# providers. If a single provider name is passed as an argument, only that
# provider is tested. The provider name must be one of the entries in the
# INTERNAL_PROVIDERS array; otherwise the script exits with an error.
# ---------------------------------------------------------------------------
# Define the full list of supported cloud providers. Add or remove providers
# here to affect both the default (all) and validation of a single argument.
# This list mirrors the providers defined in `tests/matrix/generate_matrix.py`
# and covers all cloud and local providers supported by the CLI.
INTERNAL_PROVIDERS=(
  "aws"
  "azure"
  "google"
  "oracle"
  "openstack"
  "jetstream"
  "chameleon"
  "multipass"
  "vbox"
  "lima"
  "wsl2"
)

# Determine which providers to test based on the command line arguments.
if [ "$#" -eq 0 ]; then
  # No argument – test all providers.
  CLOUDS=("${INTERNAL_PROVIDERS[@]}")
else
  REQUESTED="$1"
  # Validate the provider name against the list.
  if [[ " ${INTERNAL_PROVIDERS[*]} " == *" $REQUESTED "* ]]; then
    CLOUDS=("$REQUESTED")
  else
    echo "Error: Unknown cloud provider '$REQUESTED'." >&2
    echo "Valid providers are: ${INTERNAL_PROVIDERS[*]}" >&2
    exit 1
  fi
fi

for CLOUD in "${CLOUDS[@]}"; do
  echo "=== Smoke test for cloud: $CLOUD ==="
  # Set the active cloud
  cmx cloud "$CLOUD"
  # Basic VM lifecycle commands
  cmx vm list
  cmx vm start
  cmx vm run hostname
  cmx vm ssh --help
  cmx vm delete
  cmx vm list
  echo "=== Completed smoke test for $CLOUD ==="
done
