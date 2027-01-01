#!/bin/bash
# System-scope install: units live in /etc/systemd/system (the --user bus is
# unavailable in the exec context). Idempotent.
set -e
sudo install -m 0644 ~/workspace/suite-intake/systemd/suite-intake.socket ~/workspace/suite-intake/systemd/suite-intake.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now suite-intake.socket
systemctl is-active suite-intake.socket
