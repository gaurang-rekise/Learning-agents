#!/usr/bin/env bash
# Run the whole suite. No dependencies beyond python3; pyyaml is optional and
# the agent-schema tests skip without it.
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
exec python3 -m unittest discover -s tests -t . -v "$@"
