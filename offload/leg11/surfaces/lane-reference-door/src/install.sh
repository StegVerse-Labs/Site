#!/bin/bash
# Install the Lane Reference Door: socket-activated on 127.0.0.1:8832.
set -e
cat > /etc/systemd/system/lane-reference-door.socket << 'EOF2'
[Unit]
Description=Lane Reference Door demand socket: the standing invitation on 127.0.0.1:8832

[Socket]
ListenStream=127.0.0.1:8832
Accept=no

[Install]
WantedBy=sockets.target
EOF2
cat > /etc/systemd/system/lane-reference-door.service << 'EOF2'
[Unit]
Description=Lane Reference Door -- local open-weight model (Qwen2.5-Omni-3B at the StegVerse AI seat) as reference and agent for the lanes, receipted to its own ledger (port 8832). DEMAND-INSTANTIATED: started by lane-reference-door.socket when an act arrives; dismisses itself after an idle interval. State (the reference ledger) lives on disk under ~/workspace/lane-reference/; dismissal loses nothing.
Requires=lane-reference-door.socket
After=lane-reference-door.socket

[Service]
ExecStart=/usr/bin/python3 /home/hatch/workspace/lane-reference/reference_door.py
WorkingDirectory=/home/hatch/workspace/lane-reference
EOF2
systemctl daemon-reload
systemctl enable --now lane-reference-door.socket
echo "lane-reference-door socket: $(systemctl is-active lane-reference-door.socket)"
