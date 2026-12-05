#!/usr/bin/env python3
"""Overwrite the first 64 bytes of the video with the ELF header found in the hidden atom.

Usage: python3 patch_elf.py video.mp4 yeti.elf
"""
import sys

ELF_HEADER_HEX = (
    "7f454c4602010100000000000000000002003e0001000000163ed60000000000"
    "de3d960000000000000000000000000000000000400038000100000000000000"
)

header = bytes.fromhex(ELF_HEADER_HEX)
assert len(header) == 64, "ELF64 header must be 64 bytes"

data = bytearray(open(sys.argv[1], "rb").read())
data[:64] = header
open(sys.argv[2], "wb").write(data)
print(f"wrote {sys.argv[2]} ({len(data)} bytes)")
