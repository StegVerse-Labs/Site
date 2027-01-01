#!/bin/bash
# GEN 02 cure (2026-11-25): install in SYSTEM scope only, beside
# every other fleet service. The GEN 01 script mixed scopes --
# user-dir copy first, stderr suppressed throughout -- which made
# the fleet restore grade this service unrestorable while it was
# healthy. No suppressed stderr on the steps that decide success.
set -e
sudo cp ~/workspace/recon-intake/systemd/recon-intake.service ~/workspace/recon-intake/systemd/recon-intake.socket /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now recon-intake.socket
echo installed
