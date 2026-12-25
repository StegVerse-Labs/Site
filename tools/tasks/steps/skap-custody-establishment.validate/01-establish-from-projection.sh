#!/bin/sh
# SKAP custody establishment: the published SKAP custody-chain
# state must descend from the custody projection
# (skap/custody/projection/). Runs in check mode; a DIVERGED or
# replay-failing published state exits non-zero and the
# transition is not established.
set -e
if [ ! -f tools/skap-custody-establish/establish.py ]; then
  cd "$(dirname "$0")/../../../.."
fi
python3 tools/skap-custody-establish/establish.py
