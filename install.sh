#!/bin/bash
# Guided installation onto an existing Raspberry Pi OS installation.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")" && pwd)
if [[ $EUID != 0 ]]; then exec sudo python3 "$ROOT/pi/setup.py" "$@"; fi
exec python3 "$ROOT/pi/setup.py" "$@"
