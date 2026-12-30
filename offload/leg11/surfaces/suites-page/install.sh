#!/bin/sh
# Leg 11 package installer for suites-page — offload completion program Leg 11 (B4/B5/B6).
# Installs this surface from the repository package onto the executing host:
# source -> $LEG11_WORKSPACE/suites-page, systemd units rendered from templates.
# State is NOT in the package: seed the state directory from the recorded
# heads in SURFACE.*.json at install time (the fold basis travels separately).
set -eu
PKG_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
LEG11_WORKSPACE=${LEG11_WORKSPACE:-"$HOME/workspace"}
TARGET="$LEG11_WORKSPACE/suites-page"
mkdir -p "$TARGET"
cp -R "$PKG_DIR/src/." "$TARGET/"
for tmpl in "$PKG_DIR"/systemd/*.tmpl; do
  [ -e "$tmpl" ] || continue
  unit=$(basename "$tmpl" .tmpl)
  sed "s|__LEG11_WORKSPACE__|$LEG11_WORKSPACE|g" "$tmpl" > "/etc/systemd/system/$unit"
done
systemctl daemon-reload
systemctl enable --now suites-page.socket systemctl enable --now suites-specimen-product.socket
echo "installed suites-page -> $TARGET"
