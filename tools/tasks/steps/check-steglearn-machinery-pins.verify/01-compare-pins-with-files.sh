#!/bin/sh
# StegLearn machinery pins: each SHA-256 the worker carries in
# MACHINERY_HASHES must equal the hash of the machinery file it
# names, in the same tree. The worker writes these pins into the
# chain entries it appends, so a stale pin puts a wrong hash on
# the chain. Read-only; a difference exits non-zero with a
# six-field refusal naming the file and the hash to carry.
set -e
if [ ! -f scripts/check_steglearn_machinery_pins.py ]; then
  cd "$(dirname "$0")/../../../.."
fi
python3 scripts/check_steglearn_machinery_pins.py
python3 -m unittest tests.test_steglearn_machinery_pins
