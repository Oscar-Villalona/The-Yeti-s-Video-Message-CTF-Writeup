#!/usr/bin/env python3
"""Dump the payload of the last top-level atom of an MP4 (the suspicious 'free' box).

Usage: python3 extract_tail.py video.mp4 tail.bin
"""
import struct
import sys

data = open(sys.argv[1], "rb").read()
offset, last = 0, None
while offset < len(data):
    size, atom_type = struct.unpack(">I4s", data[offset:offset + 8])
    last = (offset, atom_type, size)
    if size == 0:
        break
    offset += size

start, atom_type, size = last
payload = data[start + 8:start + size]  # skip the 8-byte atom header
open(sys.argv[2], "wb").write(payload)
print(f"extracted {len(payload)} bytes from '{atom_type.decode()}' atom at offset {start}")
