#!/bin/bash
# User-run setup on stock Raspberry Pi OS. Never runs automatically at boot.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
if [[ $EUID != 0 ]]; then exec sudo bash "$HERE/$(basename "$0")" "$@"; fi
[[ -f "$HERE/PedalBridge-Pi-Setup.zip" ]] || { echo 'Keep the installer ZIP beside this setup script.' >&2; exit 2; }
mkdir -p /opt/pedalbridge-installer
python3 -m zipfile -e "$HERE/PedalBridge-Pi-Setup.zip" /opt/pedalbridge-installer
exec bash /opt/pedalbridge-installer/PedalBridge/install.sh "$@"
