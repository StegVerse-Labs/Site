#!/bin/sh
# Chain-8374 establishment: the published chain-8374 state must
# descend from the custody projection (chain8374/projection/).
# Runs in check mode; a DIVERGED or replay-failing published state
# exits non-zero and the transition is not established.
set -e
if [ ! -f tools/chain8374-establish/establish.py ]; then
  cd "$(dirname "$0")/../../../.."
fi
python3 tools/chain8374-establish/establish.py
