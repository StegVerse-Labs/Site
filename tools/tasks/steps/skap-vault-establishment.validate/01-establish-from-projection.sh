#!/bin/sh
# SKAP vault establishment: the published SKAP vault-desk chain
# state must descend from the custody projection
# (skap/vault/projection/). Runs in check mode; a DIVERGED or
# replay-failing published state exits non-zero and the
# transition is not established.
set -e
if [ ! -f tools/skap-vault-establish/establish.py ]; then
  cd "$(dirname "$0")/../../../.."
fi
python3 tools/skap-vault-establish/establish.py
rc=0
