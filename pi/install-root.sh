#!/bin/bash
# Runs INSIDE an ARM64 Linux chroot. Never run against this Mac or studio OS.
set -euo pipefail
[ "$(uname -m)" = aarch64 ]
[ -f /etc/pedalbridge-image-build ]
export DEBIAN_FRONTEND=noninteractive
cd /opt/pedalbridge/source
apt-get update
apt-get install -y --no-install-recommends python3 python3-venv python3-dev build-essential libasound2-dev libjack-jackd2-dev libhidapi-hidraw0 libusb-1.0-0 cockpit-system cockpit-ws cockpit-bridge cockpit-networkmanager network-manager dnsmasq-base avahi-daemon openssh-server sudo polkitd pkexec git ripgrep curl ca-certificates iw rfkill cloud-guest-utils e2fsprogs tmux jq
id pedalbridge >/dev/null 2>&1 || useradd --system --home-dir /var/lib/pedalbridge --shell /usr/sbin/nologin --groups audio,plugdev pedalbridge
id piadmin >/dev/null 2>&1 || useradd --create-home --shell /bin/bash --groups sudo,adm,systemd-journal piadmin
# Unit-specific password/public SSH key provisioned privately, never from Git.
python3 - <<'PY'
import json,subprocess,os
from pathlib import Path
c=json.loads(Path('/run/pedalbridge-provision.json').read_text())
subprocess.run(['chpasswd'],input='piadmin:'+c['password']+'\n',text=True,check=True)
p=Path('/home/piadmin/.ssh');p.mkdir(mode=0o700,exist_ok=True);(p/'authorized_keys').write_text(c['sshPublicKey']+'\n');(p/'authorized_keys').chmod(0o600)
subprocess.run(['chown','-R','piadmin:piadmin',str(p)],check=True)
p=Path('/etc/pedalbridge');p.mkdir(mode=0o750,exist_ok=True);subprocess.run(['chown','root:pedalbridge',str(p)],check=True)
f=p/'config.json';f.write_text(json.dumps(dict(host='',port=2001,route='automatic'))+'\n');f.chmod(0o640);subprocess.run(['chown','root:pedalbridge',str(f)],check=True)
f=p/'ap.json';f.write_text(json.dumps({'ssid':c['ssid']})+'\n');f.chmod(0o600)
f=Path('/etc/NetworkManager/system-connections/pedalbridge-ap.nmconnection');f.write_text('[connection]\nid=pedalbridge-ap\ntype=wifi\ninterface-name=wlan0\nautoconnect=true\nautoconnect-priority=100\n\n[wifi]\nmode=ap\nband=bg\nssid='+c['ssid']+'\n\n[wifi-security]\nkey-mgmt=wpa-psk\npsk='+c['wifiPassword']+'\n\n[ipv4]\nmethod=shared\naddress1=10.77.0.1/24\n\n[ipv6]\nmethod=disabled\n');f.chmod(0o600)
PY
python3 -m venv /opt/pedalbridge/venv
/opt/pedalbridge/venv/bin/pip install --disable-pip-version-check -r /opt/pedalbridge/source/requirements.txt
install -m 755 /opt/pedalbridge/source/pi/admin.py /usr/local/sbin/pedalbridge-admin
printf 'piadmin ALL=(root) NOPASSWD: /usr/local/sbin/pedalbridge-admin\n' > /etc/sudoers.d/pedalbridge-dashboard
chmod 440 /etc/sudoers.d/pedalbridge-dashboard
visudo -cf /etc/sudoers.d/pedalbridge-dashboard
install -m 755 /opt/pedalbridge/source/pi/firstboot.sh /usr/local/sbin/pedalbridge-firstboot
install -m 755 /opt/pedalbridge/source/pi/network_switch.py /usr/local/sbin/pedalbridge-network-switch
install -m 755 /opt/pedalbridge/source/pi/boot_report.py /usr/local/sbin/pedalbridge-boot-report
install -m 644 /opt/pedalbridge/source/pi/image_settings.py /usr/local/sbin/image_settings.py
install -m 644 /opt/pedalbridge/source/pi/pedalbridge.service /opt/pedalbridge/source/pi/pedalbridge-firstboot.service /etc/systemd/system/
install -d /usr/share/cockpit/pedalbridge
cp /opt/pedalbridge/source/pi/cockpit/* /usr/share/cockpit/pedalbridge/
install -d /etc/ssh/sshd_config.d
printf 'PermitRootLogin no\nPasswordAuthentication no\nKbdInteractiveAuthentication no\n' > /etc/ssh/sshd_config.d/40-pedalbridge.conf
printf 'SUBSYSTEM=="hidraw", ATTRS{idVendor}=="152a", ATTRS{idProduct}=="880a", GROUP="pedalbridge", MODE="0660"\n' > /etc/udev/rules.d/70-pedalbridge-qc.rules
# Verify the pinned official Codex release before installing it.
python3 - <<'PY'
from pathlib import Path
import json,hashlib,tarfile
c=json.loads(Path('/opt/pedalbridge/source/pi/codex-release.json').read_text());p=Path('/run/codex.tar.gz');assert hashlib.sha256(p.read_bytes()).hexdigest()==c['sha256']
with tarfile.open(p) as t:
 members=[m for m in t.getmembers() if m.isfile() and m.name.endswith('codex-aarch64-unknown-linux-musl')];assert len(members)==1
 out=Path('/usr/local/bin/codex');out.write_bytes(t.extractfile(members[0]).read());out.chmod(0o755)
PY
install -d /usr/share/doc/codex
install -m 644 /opt/pedalbridge/source/pi/CODEX-LICENSE /usr/share/doc/codex/LICENSE
install -d -m 700 -o piadmin -g piadmin /home/piadmin/.codex
printf 'approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n' > /home/piadmin/.codex/config.toml
chown piadmin:piadmin /home/piadmin/.codex/config.toml
chmod 600 /home/piadmin/.codex/config.toml
install -d -m 755 -o piadmin -g piadmin /home/piadmin/Projects
if [ -f /opt/pedalbridge/source/.source-history.bundle ]; then
 runuser -u piadmin -- git clone --branch main /opt/pedalbridge/source/.source-history.bundle /home/piadmin/Projects/PedalBridge
 runuser -u piadmin -- git -C /home/piadmin/Projects/PedalBridge remote set-url origin https://github.com/privatezer0/PedalBridge.git
else
 cp -a /opt/pedalbridge/source /home/piadmin/Projects/PedalBridge
 chown -R piadmin:piadmin /home/piadmin/Projects/PedalBridge
fi
if [ -d /home/piadmin/Projects/PedalBridge/.git ]; then
runuser -u piadmin -- git -C /home/piadmin/Projects/PedalBridge config user.name 'Private Zero'
runuser -u piadmin -- git -C /home/piadmin/Projects/PedalBridge config user.email privatezer0@users.noreply.github.com
fi
printf '\ncd ~/Projects/PedalBridge\n' >> /home/piadmin/.bashrc
printf 'pedalbridge\n' > /etc/hostname
printf '127.0.0.1 localhost\n127.0.1.1 pedalbridge\n::1 localhost ip6-localhost ip6-loopback\n' > /etc/hosts
printf 'REGDOMAIN=US\n' > /etc/default/crda
# Persistent regulatory domain for Pi's onboard radio.
printf 'options cfg80211 ieee80211_regdom=US\n' > /etc/modprobe.d/pedalbridge-wifi.conf
# Disable generic cloud user provisioning; our provisioned user/firstboot owns setup.
mkdir -p /etc/cloud
touch /etc/cloud/cloud-init.disabled
systemctl enable NetworkManager avahi-daemon ssh cockpit.socket pedalbridge-firstboot.service pedalbridge.service
install -d /etc/avahi/services
printf '<service-group><name replace-wildcards="yes">PedalBridge on %%h</name><service><type>_https._tcp</type><port>9090</port></service></service-group>\n' > /etc/avahi/services/pedalbridge-dashboard.service
systemctl disable rpi-eeprom-update.service || true
rm -f /etc/ssh/sshd_config.d/rename_user.conf
# New host and Cockpit keys are generated on the actual Pi, not shared in this image.
rm -f /etc/ssh/ssh_host_* /etc/cockpit/ws-certs.d/*.cert /etc/cockpit/ws-certs.d/*.key
truncate -s 0 /etc/machine-id
rm -f /var/lib/dbus/machine-id
ln -s /etc/machine-id /var/lib/dbus/machine-id
apt-get clean
rm -rf /var/lib/apt/lists/* /var/lib/cloud/*
python3 /opt/pedalbridge/source/pi/image_settings.py --root /
# Builder must also run image_settings.py --boot on the mounted FAT partition.
rm -f /etc/pedalbridge-image-build
codex --version
/opt/pedalbridge/venv/bin/python -m unittest discover -s /opt/pedalbridge/source/tests -q
