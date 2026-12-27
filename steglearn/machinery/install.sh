#!/bin/bash
# Install the StegLearn face origin: a static server for the eight
# lesson pages on 127.0.0.1:8823, behind the steglearn.stegverse.org
# tunnel ingress. State is the page files on disk in this directory;
# the service holds nothing else.
set -e
cat > /etc/systemd/system/steglearn-face.service << 'EOF'
[Unit]
Description=StegLearn face origin -- the eight lesson pages on 127.0.0.1:8823, served at steglearn.stegverse.org via tunnel ingress.
After=network.target

[Service]
ExecStart=/usr/bin/python3 /home/hatch/workspace/steglearn-face/serve.py
WorkingDirectory=/home/hatch/workspace/steglearn-face
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now steglearn-face.service
echo "steglearn-face: $(systemctl is-active steglearn-face.service)"
