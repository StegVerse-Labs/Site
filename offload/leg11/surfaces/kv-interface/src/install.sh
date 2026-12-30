#!/bin/bash
# Install/refresh the KV member interface service (kv-interface.service).
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
cat > /etc/systemd/system/kv-interface.service <<EOF
[Unit]
Description=KV member interface (one-card entry + EOS over the member KV)
After=network.target

[Service]
Type=simple
WorkingDirectory=$DIR
Environment=KV_INTERFACE_PORT=8825
ExecStart=/usr/bin/python3 $DIR/run.py
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable kv-interface.service >/dev/null 2>&1
systemctl restart kv-interface.service
systemctl is-active kv-interface.service
