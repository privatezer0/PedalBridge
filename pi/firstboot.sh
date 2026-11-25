#!/bin/bash
set -euo pipefail
if [ -f /var/lib/pedalbridge-provisioned ]; then exit 0; fi
# No account/token/host-key reuse when this private image is freshly flashed.
ssh-keygen -A
install -d -m 700 -o pedalbridge -g pedalbridge /var/lib/pedalbridge
rfkill unblock wifi || true
nmcli radio wifi on || true
nmcli connection reload
# Country is per-unit provisioning, fixed US for this owner's image.
iw reg set US || true
systemctl restart avahi-daemon
# Expand only the filesystem mounted as this Pi's root, never another device.
rootdev=$(findmnt -n -o SOURCE /)
if [[ "$rootdev" =~ ^/dev/(mmcblk[0-9]+p|sd[a-z]+|nvme[0-9]+n[0-9]+p)2$ ]]; then
 parent="/dev/$(lsblk -n -o PKNAME "$rootdev" | head -1)"
 growpart "$parent" 2 || true
 resize2fs "$rootdev"
fi
touch /var/lib/pedalbridge-provisioned
