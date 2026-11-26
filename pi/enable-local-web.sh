#!/bin/bash
# Explicit owner-only appliance mode: Wi-Fi/private-link access replaces web login.
set -euo pipefail
[ "$(uname -s)" = Linux ] && [ "$EUID" = 0 ] && [ "$#" -ge 1 ] && [ "$#" -le 2 ]
admin=$1
units=/etc/systemd/system; config=/etc/pedalbridge; helper=/usr/local/sbin/pedalbridge-web-access
if [ "${2:-}" = --runtime ]; then
    units=/run/systemd/system; config=/run/pedalbridge; helper=/run/pedalbridge/web-access
elif [ "$#" != 1 ]; then
    exit 2
fi
[[ "$admin" =~ ^[a-z_][a-z0-9_-]{0,31}$ ]]
getent passwd "$admin" >/dev/null
group=$(id -gn "$admin")
install -d -m 750 "$config"
cat > "$config/web-access.nft" <<'NFT'
table inet pedalbridge_web {
    chain input {
        type filter hook input priority -5; policy accept;
        tcp dport 9090 iifname "lo" accept
        tcp dport 9090 iifname { "eth0", "wlan0" } ip saddr { 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, 169.254.0.0/16 } accept
        tcp dport 9090 iifname { "eth0", "wlan0" } ip6 saddr { fe80::/10, fc00::/7 } accept
        tcp dport 9090 drop
    }
}
NFT
chmod 600 "$config/web-access.nft"
cat > "$helper" <<'SH'
#!/bin/bash
set -euo pipefail
temporary=$(mktemp)
trap 'rm -f "$temporary"' EXIT
if nft list table inet pedalbridge_web >/dev/null 2>&1; then
    echo 'delete table inet pedalbridge_web' >> "$temporary"
fi
SH
printf 'cat %q >> "$temporary"\n' "$config/web-access.nft" >> "$helper"
cat >> "$helper" <<'SH'
nft -f "$temporary"
SH
chmod 755 "$helper"
cat > "$units/pedalbridge-web-access.service" <<UNIT
[Unit]
Description=Restrict the owner-session web console to private Pi links
After=nftables.service
Before=cockpit.service

[Service]
Type=oneshot
ExecStart=$helper
RemainAfterExit=yes
UNIT
install -d "$units/cockpit.service.d"
cat > "$units/cockpit.service.d/pedalbridge-access.conf" <<'UNIT'
[Unit]
Requires=pedalbridge-web-access.service
After=pedalbridge-web-access.service
UNIT
for unit in cockpit-wsinstance-https@.service cockpit-wsinstance-http.service; do
    install -d "$units/$unit.d"
    cat > "$units/$unit.d/pedalbridge-local.conf" <<UNIT
[Service]
DynamicUser=no
User=$admin
Group=$group
PAMName=login
ExecStart=
ExecStart=/usr/lib/cockpit/cockpit-ws --for-tls-proxy --port=0 --local-session=/usr/bin/cockpit-bridge
ProtectSystem=no
PrivateDevices=no
PrivateIPC=no
ProtectKernelTunables=no
ProtectControlGroups=no
MemoryDenyWriteExecute=no
NoNewPrivileges=no
SystemCallFilter=
RestrictAddressFamilies=
UNIT
done
systemctl daemon-reload
systemctl restart pedalbridge-web-access.service
systemctl restart cockpit.service
echo 'Local owner-session web mode enabled; HTTPS and bridge pairing are retained.'
