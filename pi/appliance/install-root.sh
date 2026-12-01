#!/bin/bash
# Offline clean-image root only. Never run on an existing/owner Pi.
set -euo pipefail
[[ $(uname -m) == aarch64 && $EUID == 0 && -f /etc/pedalbridge-appliance-image ]]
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
apt-get install -y --no-install-recommends python3-venv python3-dev python3-yaml build-essential libasound2-dev libjack-jackd2-dev libhidapi-hidraw0 libusb-1.0-0 bluez avahi-daemon iw rfkill sudo network-manager cockpit-ws cockpit-bridge cockpit-system cockpit-networkmanager dnsmasq-base tzdata openssh-server
id pedalbridge >/dev/null 2>&1 || useradd --system --home-dir /var/lib/pedalbridge --shell /usr/sbin/nologin --groups audio,plugdev pedalbridge
install -d -m 700 -o pedalbridge -g pedalbridge /var/lib/pedalbridge
python3 -m venv /opt/pedalbridge/venv
/opt/pedalbridge/venv/bin/pip install --disable-pip-version-check -r "$SOURCE/requirements.txt"
python3 "$SOURCE/pi/configure-bluetooth.py"
install -d /etc/pedalbridge /etc/systemd/system/pedalbridge.service.d /var/lib/NetworkManager
# Explicit offline radio readiness; never depend on first-boot network being up.
printf '[main]\nNetworkingEnabled=true\nWirelessEnabled=true\nWWANEnabled=true\n' > /var/lib/NetworkManager/NetworkManager.state
printf '{"host":"","port":2001,"route":"automatic"}\n' > /etc/pedalbridge/config.json
chown root:pedalbridge /etc/pedalbridge /etc/pedalbridge/config.json
chmod 750 /etc/pedalbridge;chmod 640 /etc/pedalbridge/config.json
install -m 644 "$SOURCE/pi/appliance_account.py" /usr/local/sbin/appliance_account.py
install -m 644 "$SOURCE/pi/live_config.py" /usr/local/sbin/live_config.py
for program in tablet_settings admin network_switch network_watch; do install -m 755 "$SOURCE/pi/$program.py" "/usr/local/sbin/pedalbridge-${program//_/-}"; done
printf 'pedalbridge ALL=(root) NOPASSWD: /usr/local/sbin/pedalbridge-tablet-settings\n' > /etc/sudoers.d/pedalbridge-tablet-settings
chmod 440 /etc/sudoers.d/pedalbridge-tablet-settings
visudo -cf /etc/sudoers.d/pedalbridge-tablet-settings
for unit in pedalbridge-network-boot.service pedalbridge-network-watch.service pedalbridge-network-watch.timer; do install -m 644 "$SOURCE/pi/$unit" "/etc/systemd/system/$unit"; done
install -m 644 "$SOURCE/pi/pedalbridge-live.service" /etc/systemd/system/pedalbridge.service
# The common helper starts directly. It does not require a user, Wi-Fi country,
# cloud-init completion, a hotspot or any custom first-boot service.
# One-time owner SSH setup uses the same fixed, validated privileged helper.
printf '[Service]\nProtectHome=no\nReadWritePaths=/etc /home /var/log /var/mail\n' > /etc/systemd/system/pedalbridge.service.d/20-appliance-setup.conf
install -d /etc/systemd/system/ssh.service.d
printf '[Service]\nExecStartPre=\nExecStartPre=/usr/bin/ssh-keygen -A\nExecStartPre=/usr/sbin/sshd -t\n' > /etc/systemd/system/ssh.service.d/20-appliance-hostkeys.conf
install -d /etc/ssh/sshd_config.d
printf 'PermitRootLogin no\nPasswordAuthentication yes\n' > /etc/ssh/sshd_config.d/45-pedalbridge-appliance.conf
install -d /usr/share/cockpit/pedalbridge
cp "$SOURCE/pi/cockpit/"* /usr/share/cockpit/pedalbridge/
printf 'SUBSYSTEM=="hidraw", ATTRS{idVendor}=="152a", ATTRS{idProduct}=="880a", GROUP="pedalbridge", MODE="0660"\n' > /etc/udev/rules.d/70-pedalbridge-qc.rules
install -d /etc/wireplumber/wireplumber.conf.d
install -m 644 "$SOURCE/pi/80-pedalbridge-no-ble-midi.conf" /etc/wireplumber/wireplumber.conf.d/
# Appliance onboarding is over Bluetooth, not cloud-init or Imager.
# Use the supported disable marker so remote/user/country provisioning cannot
# hold startup while offline. SSH key creation is independent in its own service.
touch /etc/cloud/cloud-init.disabled
for unit in pedalbridge-network-boot.service pedalbridge-network-watch.service; do
 install -d "/etc/systemd/system/$unit.d"
 printf '[Unit]\nConditionPathExists=/etc/NetworkManager/system-connections/pedalbridge-ap.nmconnection\n' > "/etc/systemd/system/$unit.d/20-appliance-setup.conf"
done
systemctl disable cockpit.socket
# The stock interactive account wizard must not block a headless appliance.
# There is no enabled shared login. Owners create their SSH login from the tablet.
install -d /etc/systemd/system/bluetooth.service.d
printf '[Service]\nExecStartPre=/usr/sbin/rfkill unblock bluetooth\n' > /etc/systemd/system/bluetooth.service.d/20-appliance-radio.conf
systemctl mask userconfig.service
systemctl enable NetworkManager avahi-daemon bluetooth ssh pedalbridge.service pedalbridge-network-boot.service pedalbridge-network-watch.timer
rm -f /etc/ssh/ssh_host_* /var/lib/systemd/random-seed
# Stock SSH key generation uses ConditionFirstBoot=yes. An empty machine-id
# deliberately means NOT first boot; retain the official first-boot semantics.
printf 'uninitialized\n' > /etc/machine-id
# systemd presets units during first boot. Preserve the appliance's explicit
# policy without changing any stock SSH, login or home-network choices.
install -d /etc/systemd/system-preset
printf 'enable NetworkManager.service\nenable bluetooth.service\nenable avahi-daemon.service\nenable ssh.service\nenable pedalbridge.service\nenable pedalbridge-network-boot.service\nenable pedalbridge-network-watch.timer\ndisable cockpit.socket\n' > /etc/systemd/system-preset/00-pedalbridge.preset
apt-get clean
rm -rf /var/lib/apt/lists/*
