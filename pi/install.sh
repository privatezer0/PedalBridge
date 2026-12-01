#!/bin/bash
# Standalone ARM64 Pi installation. Never copies the builder's accounts or networks.
set -euo pipefail
if [[ $(uname -s) != Linux || $(uname -m) != aarch64 || $EUID != 0 ]]; then echo 'Run with sudo on 64-bit Raspberry Pi OS.' >&2; exit 2; fi
SOURCE=$(cd "$(dirname "$0")/.." && pwd)
ADMIN=${PEDALBRIDGE_ADMIN:-${SUDO_USER:-}}
[[ $ADMIN =~ ^[a-z_][a-z0-9_-]{0,31}$ && $ADMIN != root ]] || { echo 'Set PEDALBRIDGE_ADMIN to your existing Pi login.' >&2; exit 2; }
getent passwd "$ADMIN" >/dev/null
systemctl is-active --quiet NetworkManager || { echo 'NetworkManager must already manage this Pi.' >&2; exit 2; }
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends python3-venv python3-dev build-essential libasound2-dev libjack-jackd2-dev libhidapi-hidraw0 libusb-1.0-0 bluez avahi-daemon iw rfkill sudo cockpit-ws cockpit-bridge cockpit-system cockpit-networkmanager dnsmasq-base
BACKUP=/var/backups/pedalbridge-install/$(date -u +%Y%m%dT%H%M%SZ)
install -d -m 700 "$BACKUP"
for path in /etc/pedalbridge /etc/systemd/system/pedalbridge.service; do if [[ -e $path ]]; then cp -a "$path" "$BACKUP/"; fi; done
systemctl stop pedalbridge.service 2>/dev/null || true
install -d /opt/pedalbridge/source
# Archive contains source and public assets only. Keep runtime state elsewhere.
if [[ $SOURCE != /opt/pedalbridge/source ]]; then tar -C "$SOURCE" --exclude=__pycache__ --exclude='*.pyc' -cf - requirements.txt LICENSE README.md ACKNOWLEDGMENTS.md pedalbridge pi scripts mac third_party assets docs | tar -C /opt/pedalbridge/source -xf -; fi
SOURCE=/opt/pedalbridge/source
id pedalbridge >/dev/null 2>&1 || useradd --system --home-dir /var/lib/pedalbridge --shell /usr/sbin/nologin --groups audio,plugdev pedalbridge
install -d -m 700 -o pedalbridge -g pedalbridge /var/lib/pedalbridge
python3 -m venv /opt/pedalbridge/venv
/opt/pedalbridge/venv/bin/pip install --disable-pip-version-check -r "$SOURCE/requirements.txt"
python3 "$SOURCE/pi/configure-bluetooth.py"
if [[ -d /usr/share/wireplumber ]]; then install -d /etc/wireplumber/wireplumber.conf.d;install -m 644 "$SOURCE/pi/80-pedalbridge-no-ble-midi.conf" /etc/wireplumber/wireplumber.conf.d/80-pedalbridge-no-ble-midi.conf; fi
if [[ ! -f /etc/pedalbridge/config.json ]]; then
 install -d -m 750 /etc/pedalbridge
 printf '{"host":"","port":2001,"route":"automatic"}\n' > /etc/pedalbridge/config.json
fi
# Generate a new per-device hotspot password locally; no preset owner credentials.
if [[ ! -f /etc/NetworkManager/system-connections/pedalbridge-ap.nmconnection ]]; then
 PROVISION=$(mktemp);chmod 600 "$PROVISION";trap 'rm -f "$PROVISION"' EXIT
 python3 - "$PROVISION" <<'PY'
import json,secrets,sys
from pathlib import Path
Path(sys.argv[1]).write_text(json.dumps(dict(ssid='PedalBridge-'+secrets.token_hex(2).upper(),wifiPassword=secrets.token_urlsafe(15))))
PY
 python3 "$SOURCE/pi/live_config.py" --provision "$PROVISION" --admin "$ADMIN"
 rm -f "$PROVISION";trap - EXIT
fi
chown root:pedalbridge /etc/pedalbridge /etc/pedalbridge/config.json
chmod 750 /etc/pedalbridge;chmod 640 /etc/pedalbridge/config.json
install -m 644 "$SOURCE/pi/appliance_account.py" /usr/local/sbin/appliance_account.py
install -m 644 "$SOURCE/pi/live_config.py" /usr/local/sbin/live_config.py
for program in tablet_settings admin network_switch network_watch; do install -m 755 "$SOURCE/pi/$program.py" "/usr/local/sbin/pedalbridge-${program//_/-}"; done
printf 'pedalbridge ALL=(root) NOPASSWD: /usr/local/sbin/pedalbridge-tablet-settings\n' > /etc/sudoers.d/pedalbridge-tablet-settings
printf '%s ALL=(root) NOPASSWD: /usr/local/sbin/pedalbridge-admin\n' "$ADMIN" > /etc/sudoers.d/pedalbridge-dashboard
chmod 440 /etc/sudoers.d/pedalbridge-{tablet-settings,dashboard}
visudo -cf /etc/sudoers.d/pedalbridge-tablet-settings;visudo -cf /etc/sudoers.d/pedalbridge-dashboard
for unit in pedalbridge-network-boot.service pedalbridge-network-watch.service pedalbridge-network-watch.timer; do install -m 644 "$SOURCE/pi/$unit" "/etc/systemd/system/$unit"; done
install -m 644 "$SOURCE/pi/pedalbridge-live.service" /etc/systemd/system/pedalbridge.service
install -d /usr/share/cockpit/pedalbridge;cp "$SOURCE/pi/cockpit/"* /usr/share/cockpit/pedalbridge/
printf 'SUBSYSTEM=="hidraw", ATTRS{idVendor}=="152a", ATTRS{idProduct}=="880a", GROUP="pedalbridge", MODE="0660"\n' > /etc/udev/rules.d/70-pedalbridge-qc.rules
udevadm control --reload-rules;udevadm trigger --subsystem-match=hidraw --action=change
# Keep the Pi's current working Wi-Fi/Ethernet connection and its regulatory region.
nmcli connection load /etc/NetworkManager/system-connections/pedalbridge-ap.nmconnection
systemctl daemon-reload
systemctl disable --now cockpit.socket
systemctl enable --now avahi-daemon bluetooth pedalbridge.service
systemctl enable pedalbridge-network-boot.service
systemctl enable --now pedalbridge-network-watch.timer
printf '\nPedalBridge installed. Existing SSH/login/Wi-Fi settings preserved.\nChoose this helper in StadiumPad or QCPad over Bluetooth.\nHotspot details stay in /etc/NetworkManager/system-connections/pedalbridge-ap.nmconnection (root only).\nCodex is optional; install and sign in with your own account separately.\n'
