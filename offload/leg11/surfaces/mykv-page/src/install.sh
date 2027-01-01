#!/bin/bash
# Install/refresh the MyKV product page service (mykv-page.service).
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
cat > /etc/systemd/system/mykv-page.service <<EOF
[Unit]
Description=MyKV product page (announcement + SV-011 paper)
After=network.target

[Service]
Type=simple
WorkingDirectory=$DIR
Environment=MYKV_PORT=8824
ExecStart=/usr/bin/python3 $DIR/serve.py
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable mykv-page.service >/dev/null 2>&1
systemctl restart mykv-page.service
systemctl is-active mykv-page.service
