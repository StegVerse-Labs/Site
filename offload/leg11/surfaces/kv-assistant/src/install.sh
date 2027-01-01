#!/bin/bash
# Installs/restores the KV Assistant DEMAND-INSTANTIATION units. Idempotent.
set -e
systemctl stop kv-assistant.service 2>/dev/null || true
cp /home/hatch/workspace/kv-assistant/systemd/kv-assistant.service /etc/systemd/system/kv-assistant.service
cp /home/hatch/workspace/kv-assistant/systemd/kv-assistant.socket /etc/systemd/system/kv-assistant.socket
systemctl daemon-reload
systemctl disable kv-assistant.service 2>/dev/null || true
systemctl enable --now kv-assistant.socket
systemctl is-active kv-assistant.socket
