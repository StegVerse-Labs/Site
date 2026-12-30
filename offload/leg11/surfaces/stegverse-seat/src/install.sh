#!/bin/bash
# Idempotent installer for the StegVerse seat DEMAND-INSTANTIATION
# units (broker form). Restores the units after a VM replacement.
#
# Only the SOCKET is enabled. The service is never enabled and never
# started by this script — an arriving act instantiates the broker
# through the socket; an inference act births the model backend; the
# broker dismisses both when idle. A healthy at-rest state is:
# socket active, service inactive, no model in memory, and /health
# answering on demand (the broker answers it without loading the
# model — a probe is an act, but a health act births only the
# broker, never the weights).
set -euo pipefail
BASE="$HOME/workspace/stegverse-seat"
mkdir -p "$BASE/logs"
# A resident seat from the pre-demand form may still hold the port;
# stop it so the socket can take over. No-op on a fresh VM.
systemctl stop stegverse-seat.service 2>/dev/null || true
cp "$BASE/stegverse-seat.service" /etc/systemd/system/stegverse-seat.service
cp "$BASE/stegverse-seat.socket" /etc/systemd/system/stegverse-seat.socket
systemctl daemon-reload
systemctl disable stegverse-seat.service 2>/dev/null || true
systemctl enable --now stegverse-seat.socket
echo "installed; socket: $(systemctl is-active stegverse-seat.socket)"
