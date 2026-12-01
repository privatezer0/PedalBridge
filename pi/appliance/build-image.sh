#!/bin/bash
# New image FILE only, in an isolated ARM64 Linux builder. No device writes.
set -euo pipefail
[[ $(uname -s) == Linux && $(uname -m) == aarch64 && $EUID == 0 ]]
[[ $# == 4 ]] || { echo 'Usage: build-image.sh STOCK.img PUBLIC-INSTALLER.tar.gz OUTPUT.img STOCK-SHA256' >&2; exit 2; }
base=$(realpath "$1");source=$(realpath "$2");output=$(realpath -m "$3");expected=$4
[[ -f $base && -f $source && ! -e $output && $base != /dev/* && $source != /dev/* && $output != /dev/* && $output == *.img && $expected =~ ^[a-f0-9]{64}$ ]]
[[ $(stat -c %s "$base") -le 6442450944 ]]
printf '%s  %s\n' "$expected" "$base" | sha256sum --check --status
# Validate the public source archive and every checksum before any extraction.
python3 - "$source" <<'PY'
import hashlib,json,pathlib,sys,tarfile
with tarfile.open(sys.argv[1]) as t:
 members=t.getmembers();names=[m.name for m in members]
 if len(set(names))!=len(names):raise ValueError('Duplicate archive members')
 for m in members:
  p=pathlib.PurePosixPath(m.name)
  if not m.isfile() or p.is_absolute() or '..' in p.parts or not m.name.startswith('PedalBridge/') or set(p.parts)&{'.git','work','build','.ssh','.codex','__pycache__'} or p.suffix in {'.key','.pem','.p12','.mobileprovision'}:raise ValueError('Not a clean public source archive')
 manifest=json.load(t.extractfile('PedalBridge/SOURCE-SHA256.json'))
 if set(names)!={'PedalBridge/'+n for n in manifest}|{'PedalBridge/SOURCE-SHA256.json'}:raise ValueError('Source manifest differs')
 for n,h in manifest.items():
  if hashlib.sha256(t.extractfile('PedalBridge/'+n).read()).hexdigest()!=h:raise ValueError('Source checksum mismatch')
PY
cp --sparse=always "$base" "$output"
truncate -s 6G "$output"
loop=$(losetup --find --show --partscan "$output");root=$(mktemp -d)
cleanup(){ for p in run proc sys dev/pts dev boot/firmware ''; do mountpoint -q "$root/$p" && umount "$root/$p" || true; done;losetup -d "$loop" || true;rmdir "$root" || true; }
trap cleanup EXIT
growpart "$loop" 2
partprobe "$loop"
e2fsck -fy "${loop}p2" || [[ $? == 1 ]]
resize2fs "${loop}p2"
mount "${loop}p2" "$root";mount "${loop}p1" "$root/boot/firmware"
install -d "$root/opt/pedalbridge/source"
tar -xf "$source" --strip-components=1 -C "$root/opt/pedalbridge/source"
[[ ! -e $root/etc/pedalbridge/config.json && ! -e $root/var/lib/pedalbridge-image-ready ]]
touch "$root/etc/pedalbridge-appliance-image"
printf '#!/bin/sh\nexit 101\n' > "$root/usr/sbin/policy-rc.d";chmod 755 "$root/usr/sbin/policy-rc.d"
for p in dev sys; do mount --bind "/$p" "$root/$p"; done
mount -t devpts devpts "$root/dev/pts";mount -t proc proc "$root/proc";mount -t tmpfs tmpfs "$root/run"
rm -f "$root/etc/resolv.conf";cp -L /etc/resolv.conf "$root/etc/resolv.conf"
chroot "$root" /bin/bash /opt/pedalbridge/source/pi/appliance/install-root.sh
rm "$root/usr/sbin/policy-rc.d" "$root/etc/resolv.conf"
ln -s /run/NetworkManager/resolv.conf "$root/etc/resolv.conf"
# Keep official firmware/kernel/boot settings. No custom first-boot shell hook.
# The filesystem has already been sized offline; no unattended second resize.
python3 - "$root/boot/firmware/cmdline.txt" <<'BOOT'
from pathlib import Path
import re,sys
p=Path(sys.argv[1]);s=p.read_text()
s=re.sub(r'(?:^|\s)init=\S*resize\S*','',s)
p.write_text(s.strip()+'\n')
BOOT
sync
# Filesystem check remains offline, after unmount. Never grow at physical boot.
for p in run proc sys dev/pts dev boot/firmware ''; do mountpoint -q "$root/$p" && umount "$root/$p"; done
e2fsck -fn "${loop}p2"
sha256sum "$output"
