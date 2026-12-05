#!/usr/bin/env python3
"""List the top-level atoms (boxes) of an MP4 file.

Usage: python3 mp4_atoms.py video.mp4
"""
import struct
import sys

data = open(sys.argv[1], "rb").read()
offset = 0
print(f"{'offset':>10}  {'type':6}  {'size':>10}")
while offset < len(data):
    size, atom_type = struct.unpack(">I4s", data[offset:offset + 8])
    print(f"{offset:>10}  {atom_type.decode(errors='replace'):6}  {size:>10}")
    if size == 0:  # atom runs to end of file
        break
    offset += size
print(f"file size: {len(data)}")
