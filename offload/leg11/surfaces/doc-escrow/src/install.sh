#!/bin/bash
# Installs/restores the doc-escrow DEMAND-INSTANTIATION units.
# Idempotent. Run after VM replacement.
#
# Only the SOCKET is enabled. The service is never enabled and never
# started by this script -- an arriving act instantiates it through
# the socket, and the instance dismisses itself when idle.
set -e
systemctl stop doc-escrow.service 2>/dev/null || true
cp /home/hatch/workspace/doc-escrow/systemd/doc-escrow.service /etc/systemd/system/doc-escrow.service
cp /home/hatch/workspace/doc-escrow/systemd/doc-escrow.socket /etc/systemd/system/doc-escrow.socket
systemctl daemon-reload
systemctl disable doc-escrow.service 2>/dev/null || true
systemctl enable --now doc-escrow.socket
systemctl is-active doc-escrow.socket
