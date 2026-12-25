#!/bin/sh
# Recheck establishment: the published recheck state must descend
# from the custody projection (recheck/projection/). Runs in check
# mode; a DIVERGED or replay-failing published state exits non-zero
# and the transition is not established.
set -e
if [ ! -f tools/recheck-establish/establish.py ]; then
  cd "$(dirname "$0")/../../../.."
fi
python3 tools/recheck-establish/establish.py
