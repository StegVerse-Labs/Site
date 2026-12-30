#!/usr/bin/env bash
# Reinstall source for the SB-002 wake clock units (VM replacement wipes
# /etc/systemd/system). Installs the HB32 heartbeat clock daemon and
# retires the hourly-timer units superseded by the 2026-11-22 amendment.
set -euo pipefail
SRC=/home/hatch/workspace/svai-wake/clock
cp "$SRC/svai-hbclock.service" /etc/systemd/system/svai-hbclock.service
systemctl disable --now svai-wake.timer 2>/dev/null || true
rm -f /etc/systemd/system/svai-wake.timer /etc/systemd/system/svai-wake.service
systemctl daemon-reload
systemctl enable --now svai-hbclock.service
systemctl status svai-hbclock.service --no-pager | head -5
