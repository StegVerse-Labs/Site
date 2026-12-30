#!/bin/bash
# Installs/restores the GitHub Items Status DEMAND-INSTANTIATION units.
# Idempotent. Run after VM replacement.
#
# Only the SOCKET is enabled. The service is never enabled and never
# started by this script — an arriving act instantiates it through
# the socket, and the instance dismisses itself when idle.
set -e
systemctl stop github-items-status.service 2>/dev/null || true
cp /home/hatch/workspace/github-items-status/systemd/github-items-status.service /etc/systemd/system/github-items-status.service
cp /home/hatch/workspace/github-items-status/systemd/github-items-status.socket /etc/systemd/system/github-items-status.socket
systemctl daemon-reload
systemctl disable github-items-status.service 2>/dev/null || true
systemctl enable --now github-items-status.socket
systemctl is-active github-items-status.socket
