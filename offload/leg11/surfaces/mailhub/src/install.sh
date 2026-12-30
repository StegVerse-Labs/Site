#!/bin/bash
# Installs/restores the MailHub DEMAND-INSTANTIATION units.
# Idempotent. Run after VM replacement.
#
# Only the SOCKET is enabled. The service is never enabled and never
# started by this script -- an arriving act instantiates it through
# the socket, and the instance dismisses itself when idle. A healthy
# at-rest state is: socket active, service inactive, and the service
# answering on demand (a probe is itself an act).
set -e
systemctl stop mailhub.service 2>/dev/null || true
cp /home/hatch/workspace/mailhub/systemd/mailhub.service /etc/systemd/system/mailhub.service
cp /home/hatch/workspace/mailhub/systemd/mailhub.socket /etc/systemd/system/mailhub.socket
systemctl daemon-reload
systemctl disable mailhub.service 2>/dev/null || true
systemctl enable --now mailhub.socket
systemctl is-active mailhub.socket
