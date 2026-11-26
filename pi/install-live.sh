#!/bin/bash
# Install on an already booted Pi. Do not use the offline image installer here.
set -euo pipefail
[ "$(uname -s)" = Linux ] && [ "$(uname -m)" = aarch64 ] && [ "$EUID" = 0 ]
[ "$#" = 5 ] || { echo 'Usage: install-live.sh ADMIN SOURCE.tar AP.json SOCKS.whl CODEX.tar.gz'; exit 2; }
admin=$1; archive=$(realpath "$2"); provision=$(realpath "$3"); socks=$(realpath "$4"); codex=$(realpath "$5")
[[ "$admin" =~ ^[a-z_][a-z0-9_-]{0,31}$ ]]
getent passwd "$admin" >/dev/null
systemctl is-active --quiet NetworkManager
[ ! -e /etc/pedalbridge-image-build ]
export DEBIAN_FRONTEND=noninteractive
proxy=${PEDALBRIDGE_DOWNLOAD_PROXY:-}
apt_options=(); pip_options=()
if [ -n "$proxy" ]; then
    apt_options=(-o "Acquire::http::Proxy=$proxy" -o "Acquire::https::Proxy=$proxy")
    pip_options=(--proxy "$proxy")
fi
if [ "${PEDALBRIDGE_SKIP_PACKAGES:-0}" != 1 ]; then
    apt-get "${apt_options[@]}" update
    apt-get -y --no-install-recommends "${apt_options[@]}" install python3-venv python3-dev build-essential libasound2-dev libjack-jackd2-dev libhidapi-hidraw0 libusb-1.0-0 cockpit-system cockpit-ws cockpit-bridge cockpit-networkmanager dnsmasq-base nftables avahi-daemon sudo polkitd pkexec git ripgrep ca-certificates iw rfkill tmux jq
fi
backup=/var/backups/pedalbridge-live/$(date -u +%Y%m%dT%H%M%SZ)
install -d -m 700 "$backup"
for path in /etc/pedalbridge /etc/systemd/system/pedalbridge.service /etc/NetworkManager/system-connections/pedalbridge-ap.nmconnection; do
    if [ -e "$path" ]; then cp -a "$path" "$backup/"; fi
done
if systemctl is-active --quiet pedalbridge.service; then systemctl stop pedalbridge.service; fi
install -d /opt/pedalbridge/source
tar -xf "$archive" -C /opt/pedalbridge/source
id pedalbridge >/dev/null 2>&1 || useradd --system --home-dir /var/lib/pedalbridge --shell /usr/sbin/nologin --groups audio,plugdev pedalbridge
install -d -m 700 -o pedalbridge -g pedalbridge /var/lib/pedalbridge
python3 -m venv /opt/pedalbridge/venv
/opt/pedalbridge/venv/bin/pip install --disable-pip-version-check --no-index "$socks"
/opt/pedalbridge/venv/bin/pip install --disable-pip-version-check "${pip_options[@]}" -r /opt/pedalbridge/source/requirements.txt
source=/opt/pedalbridge/source
python3 "$source/pi/configure-bluetooth.py"
# This dedicated Pi uses PedalBridge BLE data, not automatic Bluetooth MIDI.
# WirePlumber's MIDI client otherwise requests authenticated pairing with iPads.
if [ -d /usr/share/wireplumber ]; then
    install -d /etc/wireplumber/wireplumber.conf.d
    install -m 644 "$source/pi/80-pedalbridge-no-ble-midi.conf" /etc/wireplumber/wireplumber.conf.d/80-pedalbridge-no-ble-midi.conf
fi
python3 "$source/pi/live_config.py" --provision "$provision" --admin "$admin"
chown root:pedalbridge /etc/pedalbridge /etc/pedalbridge/config.json
chmod 750 /etc/pedalbridge
chmod 640 /etc/pedalbridge/config.json
install -m 755 "$source/pi/tablet_settings.py" /usr/local/sbin/pedalbridge-tablet-settings
printf 'pedalbridge ALL=(root) NOPASSWD: /usr/local/sbin/pedalbridge-tablet-settings\n' > /etc/sudoers.d/pedalbridge-tablet-settings
chmod 440 /etc/sudoers.d/pedalbridge-tablet-settings
visudo -cf /etc/sudoers.d/pedalbridge-tablet-settings
install -m 755 "$source/pi/admin.py" /usr/local/sbin/pedalbridge-admin
install -m 755 "$source/pi/network_switch.py" /usr/local/sbin/pedalbridge-network-switch
install -m 755 "$source/pi/network_watch.py" /usr/local/sbin/pedalbridge-network-watch
for unit in pedalbridge-network-boot.service pedalbridge-network-watch.service pedalbridge-network-watch.timer; do
    install -m 644 "$source/pi/$unit" "/etc/systemd/system/$unit"
done
install -m 644 "$source/pi/pedalbridge-live.service" /etc/systemd/system/pedalbridge.service
visudo -cf /etc/sudoers.d/pedalbridge-dashboard
install -d /usr/share/cockpit/pedalbridge
cp "$source/pi/cockpit/"* /usr/share/cockpit/pedalbridge/
printf 'SUBSYSTEM=="hidraw", ATTRS{idVendor}=="152a", ATTRS{idProduct}=="880a", GROUP="pedalbridge", MODE="0660"\n' > /etc/udev/rules.d/70-pedalbridge-qc.rules
udevadm control --reload-rules
udevadm trigger --subsystem-match=hidraw --action=change
install -d /etc/avahi/services
printf '<service-group><name replace-wildcards="yes">PedalBridge on %%h</name><service><type>_https._tcp</type><port>9090</port></service></service-group>\n' > /etc/avahi/services/pedalbridge-dashboard.service
# Only the dedicated wireless profile is activated; the working Ethernet stays up.
if ! iw reg get | grep -q 'country US:'; then raspi-config nonint do_wifi_country US; fi
rfkill unblock wifi
nmcli radio wifi on
nmcli connection load /etc/NetworkManager/system-connections/pedalbridge-ap.nmconnection
for attempt in {1..30}; do
    state=$(nmcli -g GENERAL.STATE device show wlan0)
    case "$state" in 30*|100*) break;; esac
    sleep 1
done
if [ "$(nmcli -g GENERAL.CONNECTION device show wlan0)" != pedalbridge-ap ]; then
    nmcli --wait 30 connection up pedalbridge-ap
fi
# Keep the original account, passwords, SSH host keys, machine-id, cloud-init,
# hostname, partitions, boot configuration and firmware exactly as they are.
if tar -tf "$codex" | grep -x 'bin/codex' >/dev/null; then
    python3 "$source/pi/install_codex.py" "$codex" "$source/pi/codex-package-release.json"
else
python3 - "$source/pi/codex-release.json" "$codex" <<'PY'
import hashlib,json,sys,tarfile
from pathlib import Path
release=json.loads(Path(sys.argv[1]).read_text());archive=Path(sys.argv[2])
with archive.open('rb') as stream:
    assert hashlib.file_digest(stream,'sha256').hexdigest()==release['sha256']
with tarfile.open(archive) as bundle:
    members=[item for item in bundle.getmembers() if item.isfile() and item.name.endswith('codex-aarch64-unknown-linux-musl')]
    assert len(members)==1
    path=Path('/usr/local/bin/codex');path.write_bytes(bundle.extractfile(members[0]).read());path.chmod(0o755)
PY
fi
install -d /usr/share/doc/codex
install -m 644 "$source/pi/CODEX-LICENSE" /usr/share/doc/codex/LICENSE
home=$(getent passwd "$admin" | cut -d: -f6)
install -d -m 755 -o "$admin" -g "$(id -gn "$admin")" "$home/Projects"
if [ ! -e "$home/Projects/PedalBridge" ] && [ -f "$source/.source-history.bundle" ]; then
    runuser -u "$admin" -- git clone --branch main "$source/.source-history.bundle" "$home/Projects/PedalBridge"
    runuser -u "$admin" -- git -C "$home/Projects/PedalBridge" remote set-url origin https://github.com/privatezer0/PedalBridge.git
    runuser -u "$admin" -- git -C "$home/Projects/PedalBridge" config user.name 'Private Zero'
    runuser -u "$admin" -- git -C "$home/Projects/PedalBridge" config user.email privatezer0@users.noreply.github.com
fi
install -d -m 700 -o "$admin" -g "$(id -gn "$admin")" "$home/.codex"
if [ ! -e "$home/.codex/config.toml" ]; then
    printf 'approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n' > "$home/.codex/config.toml"
    chown "$admin:$(id -gn "$admin")" "$home/.codex/config.toml"
    chmod 600 "$home/.codex/config.toml"
fi
systemctl daemon-reload
systemctl disable --now cockpit.socket
systemctl enable --now avahi-daemon pedalbridge.service
systemctl enable pedalbridge-network-boot.service
systemctl enable --now pedalbridge-network-watch.timer
PYTHONPATH="$source" /opt/pedalbridge/venv/bin/python -m unittest discover -s "$source/tests" -q
systemctl is-active NetworkManager ssh cockpit.socket pedalbridge.service
codex --version
echo 'Live setup finished. Existing login and operating-system boot settings preserved.'
