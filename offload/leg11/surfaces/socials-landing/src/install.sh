#!/bin/bash
# System-scope install: units live in /etc/systemd/system (the --user bus is
# unavailable in the exec context). Idempotent.
set -e
sudo install -m 0644 ~/workspace/socials-landing/systemd/socials-landing.socket ~/workspace/socials-landing/systemd/socials-landing.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now socials-landing.socket
systemctl is-active socials-landing.socket
