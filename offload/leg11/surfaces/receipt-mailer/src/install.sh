#!/bin/bash
# System scope only, beside every other fleet service; no
# suppressed stderr on the steps that decide success.
set -e
sudo cp ~/workspace/receipt-mailer/systemd/receipt-mailer.service ~/workspace/receipt-mailer/systemd/receipt-mailer.socket /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now receipt-mailer.socket
echo installed
