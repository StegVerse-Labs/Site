#!/bin/bash
# Install/refresh the gig-board system unit and (re)start the service.
set -e
sudo cp "$(dirname "$0")/gig-board.service" /etc/systemd/system/gig-board.service
sudo systemctl daemon-reload
sudo systemctl enable gig-board.service >/dev/null 2>&1 || true
sudo systemctl restart gig-board.service
# Bounded health wait: the service needs a few seconds to bind after restart;
# a single 1s probe races it and reports a false install failure (specimen:
# fleet restore run 2026-12-30T01:16Z, install_rc_7 with the service healthy).
for i in $(seq 1 15); do
  if curl -s http://127.0.0.1:8831/health; then echo; exit 0; fi
  sleep 1
done
curl -s http://127.0.0.1:8831/health
echo
