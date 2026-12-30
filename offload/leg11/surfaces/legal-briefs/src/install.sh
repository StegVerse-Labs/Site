#!/usr/bin/env bash
# Install Legal Briefs in the fleet's demand-instantiated form:
# socket enabled, service NOT enabled (the act instantiates it),
# idle dismissal 120 s, state on disk in this tree.
# Fleet units live on the system bus (/etc/systemd/system).
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
cp "$DIR/systemd/legal-briefs.service" /etc/systemd/system/
cp "$DIR/systemd/legal-briefs.socket" /etc/systemd/system/
systemctl daemon-reload
systemctl disable legal-briefs.service >/dev/null 2>&1 || true
systemctl enable --now legal-briefs.socket
echo "legal-briefs.socket: $(systemctl is-active legal-briefs.socket)"
echo "legal-briefs.service enabled (must be 'disabled'): $(systemctl is-enabled legal-briefs.service 2>/dev/null || true)"
