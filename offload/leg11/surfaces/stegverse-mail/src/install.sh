#!/bin/bash
# Installs/restores the StegVerse Mail DEMAND-INSTANTIATION units.
# Idempotent. Run after VM replacement.
#
# Only the SOCKET is enabled. The service is never enabled and never
# started by this script -- an arriving act instantiates it through
# the socket, and the instance dismisses itself when idle. A healthy
# at-rest state is: socket active, service inactive, and the service
# answering on demand (a probe is itself an act).
set -e
systemctl stop stegverse-mail.service 2>/dev/null || true
cp /home/hatch/workspace/stegverse-mail/systemd/stegverse-mail.service /etc/systemd/system/stegverse-mail.service
cp /home/hatch/workspace/stegverse-mail/systemd/stegverse-mail.socket /etc/systemd/system/stegverse-mail.socket
systemctl daemon-reload
systemctl disable stegverse-mail.service 2>/dev/null || true
systemctl enable --now stegverse-mail.socket
systemctl is-active stegverse-mail.socket
