#!/usr/bin/env python3
"""Fleet runner for the KV member interface (GEN 17).

Serves stegverse.kv_interface from the SDK staging tree over the
member state held beside this file. The capability's own bytes are
the SDK's; this runner only stands the surface.
"""
import os
import sys

sys.path.insert(0, "/home/hatch/workspace/sdk-capability-build")
from stegverse.kv_interface import serve

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state")
PORT = int(os.environ.get("KV_INTERFACE_PORT", "8825"))

if __name__ == "__main__":
    serve(BASE, PORT)
