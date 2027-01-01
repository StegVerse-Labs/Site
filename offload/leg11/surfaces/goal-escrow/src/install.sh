#!/bin/bash
# System-scope install: units live in /etc/systemd/system (the --user bus is
# unavailable in the exec context). Idempotent.
set -e
sudo cp ~/workspace/goal-escrow/systemd/goal-escrow.socket ~/workspace/goal-escrow/systemd/goal-escrow.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now goal-escrow.socket
systemctl is-active goal-escrow.socket
