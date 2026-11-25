#!/bin/bash
# Offline ARM64 Linux builder; input/output are image FILES, never block devices.
set -euo pipefail
[ "$(uname -s)" = Linux ] && [ "$(uname -m)" = aarch64 ]
[ "$EUID" = 0 ]
[ "$#" = 5 ] || { echo 'Usage: build-image.sh BASE.img SOURCE.tar PROVISION.json CODEX.tar.gz OUTPUT.img'; exit 2; }
base=$(realpath "$1");source=$(realpath "$2");provision=$(realpath "$3");codex=$(realpath "$4");output=$(realpath -m "$5")
[[ "$base" != /dev/* && "$output" != /dev/* && "$output" == *.img && "$base" != "$output" ]]
[ -f "$base" ] && [ ! -e "$output" ]
cp --sparse=always "$base" "$output"
truncate -s 8G "$output"
loop=$(losetup --find --show --partscan "$output");root=$(mktemp -d)
cleanup(){ for p in run proc sys dev/pts dev boot/firmware ''; do mountpoint -q "$root/$p" && umount "$root/$p" || true; done; losetup -d "$loop" || true; rmdir "$root" || true; }
trap cleanup EXIT
growpart "$loop" 2
partprobe "$loop"
e2fsck -fy "${loop}p2" || [ "$?" -eq 1 ]
resize2fs "${loop}p2"
mount "${loop}p2" "$root"
mount "${loop}p1" "$root/boot/firmware"
mkdir -p "$root/opt/pedalbridge/source"
tar -xf "$source" -C "$root/opt/pedalbridge/source"
# policy-rc.d prevents package scripts from starting daemons on the builder.
printf '#!/bin/sh\nexit 101\n' > "$root/usr/sbin/policy-rc.d";chmod 755 "$root/usr/sbin/policy-rc.d"
for p in dev sys; do mount --bind "/$p" "$root/$p"; done
mount -t devpts devpts "$root/dev/pts"
mount -t proc proc "$root/proc"
mount -t tmpfs tmpfs "$root/run"
cp "$provision" "$root/run/pedalbridge-provision.json";chmod 600 "$root/run/pedalbridge-provision.json"
cp "$codex" "$root/run/codex.tar.gz"
rm -f "$root/etc/resolv.conf"
cp -L /etc/resolv.conf "$root/etc/resolv.conf"
touch "$root/etc/pedalbridge-image-build"
chroot "$root" /bin/bash /opt/pedalbridge/source/pi/install-root.sh
rm "$root/usr/sbin/policy-rc.d"
rm "$root/etc/resolv.conf"
ln -s /run/NetworkManager/resolv.conf "$root/etc/resolv.conf"
# Keep original Pi firmware/kernel/root PARTUUID. Remove vendor one-shot resize init,
# if present, because our firstboot expands the image/card and creates identities.
python3 - "$root/boot/firmware/cmdline.txt" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text().split();s=[x for x in s if not x.startswith('init=')];p.write_text(' '.join(s)+'\n')
PY
sync
