#!/bin/bash
# Installs/restores the ecochat systemd unit. Idempotent. Run after VM replacement.
set -e
cp /home/hatch/workspace/ecosystem-chat/service/systemd/ecochat.service /etc/systemd/system/ecochat.service
systemctl daemon-reload
systemctl enable --now ecochat.service
systemctl is-active ecochat.service
