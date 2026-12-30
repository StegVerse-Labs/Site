#!/bin/bash
# System-scope install: units live in /etc/systemd/system (the --user bus is
# unavailable in the exec context). Idempotent.
set -e
sudo cp ~/workspace/facilitator-client/systemd/facilitator-client.socket ~/workspace/facilitator-client/systemd/facilitator-client.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now facilitator-client.socket
systemctl is-active facilitator-client.socket
