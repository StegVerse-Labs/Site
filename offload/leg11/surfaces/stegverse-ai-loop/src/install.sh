#!/bin/bash
# Installs/restores the stegverse-ai-loop systemd unit. Idempotent.
set -e
cp /home/hatch/workspace/stegverse-ai-loop/systemd/stegverse-ai-loop.service /etc/systemd/system/stegverse-ai-loop.service
systemctl daemon-reload
systemctl enable --now stegverse-ai-loop.service
systemctl is-active stegverse-ai-loop.service
