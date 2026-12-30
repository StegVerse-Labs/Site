#!/bin/bash
# system-state-hub installer — (re)installs the systemd unit swept by VM
# replacements. Idempotent. The unit file lives in /etc/systemd/system,
# which does NOT survive VM replacement; this script is the durable copy,
# following the fleet pattern (cf. machine-economy-endpoint/install.sh).
# Written 2026-11-28 after the second sweep of the hub unit in one day.
set -e
cat > /etc/systemd/system/system-state-hub.service <<'EOF'
[Unit]
Description=StegVerse system-state projection hub (serve.py, port 8820)
After=network.target

[Service]
Type=simple
WorkingDirectory=/home/hatch/workspace/system-state-page
ExecStart=/usr/bin/python3 /home/hatch/workspace/system-state-page/serve.py
Restart=on-failure
RestartSec=5
Environment=http_proxy=http://hatch-egress-proxy:3128
Environment=https_proxy=http://hatch-egress-proxy:3128
Environment=HTTP_PROXY=http://hatch-egress-proxy:3128
Environment=HTTPS_PROXY=http://hatch-egress-proxy:3128

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now system-state-hub.service
sleep 2
systemctl is-active system-state-hub.service
curl -s -o /dev/null -w 'local 8820 /health: %{http_code}\n' --max-time 10 http://127.0.0.1:8820/health
