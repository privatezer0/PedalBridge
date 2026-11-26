#!/bin/bash
# Explicit owner-only appliance mode: Wi-Fi/private-link access replaces web login.
set -euo pipefail
[ "$(uname -s)" = Linux ] && [ "$EUID" = 0 ] && [ "$#" = 1 ]
admin=$1
[[ "$admin" =~ ^[a-z_][a-z0-9_-]{0,31}$ ]]
getent passwd "$admin" >/dev/null
group=$(id -gn "$admin")
install -d -m 750 /etc/pedalbridge
cat > /etc/pedalbridge/web-access.nft <<'NFT'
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
chmod 600 /etc/pedalbridge/web-access.nft
cat > /usr/local/sbin/pedalbridge-web-access <<'SH'
#!/bin/bash
set -euo pipefail
temporary=$(mktemp)
trap 'rm -f "$temporary"' EXIT
if nft list table inet pedalbridge_web >/dev/null 2>&1; then
    echo 'delete table inet pedalbridge_web' >> "$temporary"
fi
cat /etc/pedalbridge/web-access.nft >> "$temporary"
nft -f "$temporary"
SH
chmod 755 /usr/local/sbin/pedalbridge-web-access
cat > /etc/systemd/system/pedalbridge-web-access.service <<'UNIT'
[Unit]
Description=Restrict the owner-session web console to private Pi links
After=nftables.service
Before=cockpit.service

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/pedalbridge-web-access
RemainAfterExit=yes
UNIT
install -d /etc/systemd/system/cockpit.service.d
cat > /etc/systemd/system/cockpit.service.d/pedalbridge-access.conf <<'UNIT'
[Unit]
Requires=pedalbridge-web-access.service
After=pedalbridge-web-access.service
UNIT
for unit in cockpit-wsinstance-https@.service cockpit-wsinstance-http.service; do
    install -d "/etc/systemd/system/$unit.d"
    cat > "/etc/systemd/system/$unit.d/pedalbridge-local.conf" <<UNIT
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
