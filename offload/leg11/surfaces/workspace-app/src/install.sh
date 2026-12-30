#!/bin/bash
# Installs/restores the workspace-app service. Idempotent.
# Run after VM replacement.
set -e
cp /home/hatch/workspace/workspace-app/systemd/workspace-app.service /etc/systemd/system/workspace-app.service
systemctl daemon-reload
systemctl enable --now workspace-app.service
systemctl is-active workspace-app.service
