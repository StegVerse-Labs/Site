#!/bin/bash
# Installs/restores the ecochat intake service DEMAND-INSTANTIATION
# units (unit sources: service/systemd/ecochat.service + .socket in
# this tree). Idempotent. Run after VM replacement, same pattern as
# the seat and EOS units.
#
# Only the SOCKET is enabled. The service is never enabled and never
# started by this script — an arriving act instantiates it through
# the socket, and the instance dismisses itself when idle. A healthy
# at-rest state is: socket active, service inactive, and the health
# surface answering on demand (a probe is itself an act).
set -e
BASE="$HOME/workspace/ecosystem-chat"
systemctl stop ecochat.service 2>/dev/null || true
cp "$BASE/service/systemd/ecochat.service" /etc/systemd/system/ecochat.service
cp "$BASE/service/systemd/ecochat.socket" /etc/systemd/system/ecochat.socket
systemctl daemon-reload
systemctl disable ecochat.service 2>/dev/null || true
systemctl enable --now ecochat.socket
systemctl is-active ecochat.socket
