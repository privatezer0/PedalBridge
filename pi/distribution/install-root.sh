#!/bin/bash
# Offline clean-image root only. Never run on an existing/owner Pi.
set -euo pipefail
[[ $(uname -m) == aarch64 && $EUID == 0 && -f /etc/pedalbridge-distribution-image ]]
[[ ! -d /var/lib/pedalbridge/identity ]]
# Current official stock OS contains a locked pi/nologin placeholder. It is not
# an owner login. Reject all enabled or additional regular accounts.
python3 - <<'CHECK_BASE'
from pathlib import Path
shadow={r.split(':')[0]:r.split(':')[1] for r in Path('/etc/shadow').read_text().splitlines()}
for line in Path('/etc/passwd').read_text().splitlines():
 row=line.split(':')
 if 1000<=int(row[2])<65534 and not (row[0]=='pi' and row[2]=='1000' and row[6]=='/usr/sbin/nologin' and shadow.get('pi','').startswith(('!','*'))):
  raise SystemExit('Choose an unprovisioned stock image, never an owner system.')
CHECK_BASE
export DEBIAN_FRONTEND=noninteractive
SOURCE=/opt/pedalbridge/source
apt-get update
apt-get install -y --no-install-recommends python3-venv python3-dev python3-yaml build-essential libasound2-dev libjack-jackd2-dev libhidapi-hidraw0 libusb-1.0-0 bluez avahi-daemon iw rfkill sudo network-manager cockpit-ws cockpit-bridge cockpit-system cockpit-networkmanager dnsmasq-base tzdata
id pedalbridge >/dev/null 2>&1 || useradd --system --home-dir /var/lib/pedalbridge --shell /usr/sbin/nologin --groups audio,plugdev pedalbridge
install -d -m 700 -o pedalbridge -g pedalbridge /var/lib/pedalbridge
python3 -m venv /opt/pedalbridge/venv
/opt/pedalbridge/venv/bin/pip install --disable-pip-version-check -r "$SOURCE/requirements.txt"
python3 "$SOURCE/pi/configure-bluetooth.py"
install -d /etc/pedalbridge /etc/systemd/system/pedalbridge.service.d /var/lib/NetworkManager
# Explicit offline radio readiness; never depend on first-boot network being up.
printf '[main]\nNetworkingEnabled=true\nWirelessEnabled=true\nWWANEnabled=true\n' > /var/lib/NetworkManager/NetworkManager.state
printf '{"host":"","port":2001,"route":"automatic"}\n' > /etc/pedalbridge/config.json
for program in tablet_settings admin network_switch network_watch; do install -m 755 "$SOURCE/pi/$program.py" "/usr/local/sbin/pedalbridge-${program//_/-}"; done
printf 'pedalbridge ALL=(root) NOPASSWD: /usr/local/sbin/pedalbridge-tablet-settings\n' > /etc/sudoers.d/pedalbridge-tablet-settings
chmod 440 /etc/sudoers.d/pedalbridge-tablet-settings
visudo -cf /etc/sudoers.d/pedalbridge-tablet-settings
for unit in pedalbridge-network-boot.service pedalbridge-network-watch.service pedalbridge-network-watch.timer; do install -m 644 "$SOURCE/pi/$unit" "/etc/systemd/system/$unit"; done
install -m 644 "$SOURCE/pi/pedalbridge-live.service" /etc/systemd/system/pedalbridge.service
install -m 644 "$SOURCE/pi/distribution/pedalbridge-image-firstboot.service" /etc/systemd/system/
install -m 644 "$SOURCE/pi/distribution/pedalbridge-image-country.service" /etc/systemd/system/
printf '[Unit]\nRequires=pedalbridge-image-firstboot.service\nAfter=pedalbridge-image-firstboot.service\n' > /etc/systemd/system/pedalbridge.service.d/10-clean-image.conf
install -d /usr/share/cockpit/pedalbridge
cp "$SOURCE/pi/cockpit/"* /usr/share/cockpit/pedalbridge/
printf 'SUBSYSTEM=="hidraw", ATTRS{idVendor}=="152a", ATTRS{idProduct}=="880a", GROUP="pedalbridge", MODE="0660"\n' > /etc/udev/rules.d/70-pedalbridge-qc.rules
install -d /etc/wireplumber/wireplumber.conf.d
install -m 644 "$SOURCE/pi/80-pedalbridge-no-ble-midi.conf" /etc/wireplumber/wireplumber.conf.d/
# Imager/cloud-init owns login, SSH keys, hostname and home Wi-Fi. Keep it intact.
# Root stays within the offline-verified image, without first-boot resizing.
install -d /etc/cloud/cloud.cfg.d
printf 'growpart:\n  mode: off\nresize_rootfs: false\n' > /etc/cloud/cloud.cfg.d/99-pedalbridge-fixed-root.cfg
for unit in pedalbridge-network-boot.service pedalbridge-network-watch.service; do
 install -d "/etc/systemd/system/$unit.d"
 printf '[Unit]\nRequires=pedalbridge-image-firstboot.service\nAfter=pedalbridge-image-firstboot.service\n' > "/etc/systemd/system/$unit.d/10-clean-image.conf"
done
systemctl disable cockpit.socket
systemctl enable NetworkManager avahi-daemon bluetooth pedalbridge-image-country.service pedalbridge-image-firstboot.service pedalbridge.service pedalbridge-network-boot.service pedalbridge-network-watch.timer
rm -f /etc/ssh/ssh_host_* /var/lib/systemd/random-seed
# Stock SSH key generation uses ConditionFirstBoot=yes. An empty machine-id
# deliberately means NOT first boot; retain the official first-boot semantics.
printf 'uninitialized\n' > /etc/machine-id
# systemd presets units during first boot. Preserve the appliance's explicit
# policy without changing any stock SSH, login or home-network choices.
install -d /etc/systemd/system-preset
printf 'enable pedalbridge-image-country.service\nenable pedalbridge-image-firstboot.service\nenable pedalbridge.service\nenable pedalbridge-network-boot.service\nenable pedalbridge-network-watch.timer\ndisable cockpit.socket\n' > /etc/systemd/system-preset/00-pedalbridge.preset
apt-get clean
rm -rf /var/lib/apt/lists/*
