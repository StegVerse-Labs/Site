#!/bin/bash
# Installs/restores the suites on-ramp DEMAND-INSTANTIATION units
# (Q-67): sockets for the page/pipeline service (127.0.0.1:8804) and
# its SPECIMEN product origin (127.0.0.1:8899). Idempotent. Run after
# VM replacement.
#
# Only the SOCKETS are enabled. The services are never enabled and
# never started by this script — an arriving act instantiates each
# through its socket, and each instance dismisses itself when idle.
# A healthy at-rest state is: both sockets active, both services
# inactive, and the health surfaces answering on demand (a probe is
# itself an act and instantiates what it probes).
set -e
# Resident instances from the pre-demand form may still hold the
# ports; stop them so the sockets can take over. No-ops on a fresh VM.
systemctl stop suites-page.service 2>/dev/null || true
systemctl stop suites-specimen-product.service 2>/dev/null || true
cp /home/hatch/workspace/suites-page/systemd/suites-page.service /etc/systemd/system/suites-page.service
cp /home/hatch/workspace/suites-page/systemd/suites-page.socket /etc/systemd/system/suites-page.socket
cp /home/hatch/workspace/suites-page/systemd/suites-specimen-product.service /etc/systemd/system/suites-specimen-product.service
cp /home/hatch/workspace/suites-page/systemd/suites-specimen-product.socket /etc/systemd/system/suites-specimen-product.socket
systemctl daemon-reload
systemctl disable suites-page.service 2>/dev/null || true
systemctl disable suites-specimen-product.service 2>/dev/null || true
systemctl enable --now suites-page.socket
systemctl enable --now suites-specimen-product.socket
systemctl is-active suites-page.socket
systemctl is-active suites-specimen-product.socket
