#!/bin/bash
# Installs/restores the kv-workspace-app service. Idempotent.
# Run after VM replacement.
set -e
cp /home/hatch/workspace/kv-workspace-app/systemd/kv-workspace-app.service /etc/systemd/system/kv-workspace-app.service
systemctl daemon-reload
systemctl enable --now kv-workspace-app.service
systemctl is-active kv-workspace-app.service
