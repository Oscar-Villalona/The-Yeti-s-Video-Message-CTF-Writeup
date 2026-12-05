#!/usr/bin/env python3
"""Feed a move string to the game through a pseudo-terminal and render the final screen.

Requires: pip install pyte
Usage:    python3 play.py ./yeti.elf <moves>
Run it inside an isolated VM or container: it executes an untrusted binary.
"""
import os
import pty
import select
import sys
import time

import pyte

binary, moves = sys.argv[1], sys.argv[2]
pid, fd = pty.fork()
if pid == 0:
    os.execv(binary, [binary])

output = b""


def read_for(seconds):
    global output
    end = time.time() + seconds
    while time.time() < end:
        ready, _, _ = select.select([fd], [], [], 0.05)
        if ready:
            try:
                output += os.read(fd, 65536)
            except OSError:
                return


read_for(1.5)
for key in moves:
    os.write(fd, key.encode())
    read_for(0.12)  # sending keys faster than the redraw loop drops moves
read_for(2)

screen = pyte.Screen(82, 34)
pyte.ByteStream(screen).feed(output)
print("\n".join(line.rstrip() for line in screen.display))
