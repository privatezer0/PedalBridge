#!/bin/bash
set -euo pipefail
if [ -f /var/lib/pedalbridge-provisioned ]; then exit 0; fi
report() { /usr/local/sbin/pedalbridge-boot-report "$1" || true; }
trap 'report failed' ERR
report starting
# Recovery networking precedes account/state initialization.
rfkill unblock wifi || true
nmcli radio wifi on || true
iw reg set US || true
nmcli connection reload
if [ -d /sys/class/net/wlan0 ]; then
  nmcli --wait 20 connection up pedalbridge-ap || true
fi
report wifi-requested
ssh-keygen -A
install -d -m 700 -o pedalbridge -g pedalbridge /var/lib/pedalbridge
systemctl restart avahi-daemon
# Keep root within the verified image; do not expand media at unattended boot.
touch /var/lib/pedalbridge-provisioned
report complete
