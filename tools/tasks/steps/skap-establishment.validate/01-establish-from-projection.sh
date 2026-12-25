#!/bin/sh
# SKAP signing establishment: the published SKAP signing-chain
# state must descend from the custody projection
# (skap/projection/). Runs in check mode; a DIVERGED or
# replay-failing published state exits non-zero and the
# transition is not established.
set -e
if [ ! -f tools/skap-establish/establish.py ]; then
  cd "$(dirname "$0")/../../../.."
fi
python3 tools/skap-establish/establish.py
