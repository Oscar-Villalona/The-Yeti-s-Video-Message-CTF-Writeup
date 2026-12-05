#!/usr/bin/env python3
"""Breadth-first search solver for the Sokoban level hidden in the Yeti binary.

Map legend:  # wall   . floor   T letter tile   A-D crates   @ player
Goal: every crate on the tile row (y=13) with x positions ascending A < B < C < D.
Moves use wasd. Explores ~14.5M states; takes a few minutes in CPython.

Usage: python3 solve_sokoban.py
"""
from collections import deque

ROWS = {
    13: "##TTT#TTTTT#",
    14: "#..#......##",
    15: "#.B.C#D##A.#",
    16: "#.#........#",
    17: "#...#@.#####",
}
X0 = 34  # screen column of the first map character
TILE_ROW = 13

walls, crates, player = set(), {}, None
for y, row in ROWS.items():
    for i, ch in enumerate(row):
        x = X0 + i
        if ch == "#":
            walls.add((x, y))
        elif ch in "ABCD":
            crates[ch] = (x, y)
        elif ch == "@":
            player = (x, y)
for x in range(X0 - 4, X0 + 16):  # solid rows above and below
    walls.update({(x, 12), (x, 18)})

MOVES = {"w": (0, -1), "s": (0, 1), "a": (-1, 0), "d": (1, 0)}
start = (player, tuple(crates[c] for c in "ABCD"))
seen = {start: ""}
queue = deque([start])
solutions = {}

while queue:
    state = queue.popleft()
    pos, boxes = state
    path = seen[state]
    if all(b[1] == TILE_ROW for b in boxes):
        xs = [b[0] for b in boxes]
        if xs == sorted(xs) and tuple(xs) not in solutions:
            solutions[tuple(xs)] = path
        continue
    for key, (dx, dy) in MOVES.items():
        nxt = (pos[0] + dx, pos[1] + dy)
        if nxt in walls:
            continue
        new_boxes = list(boxes)
        if nxt in boxes:
            beyond = (nxt[0] + dx, nxt[1] + dy)
            if beyond in walls or beyond in boxes:
                continue
            new_boxes[boxes.index(nxt)] = beyond
        new_state = (nxt, tuple(new_boxes))
        if new_state not in seen:
            seen[new_state] = path + key
            queue.append(new_state)

print(f"states explored: {len(seen)}")
for xs, path in solutions.items():
    print(f"crate columns A-D: {xs}  moves: {len(path)}")
    print(path)
