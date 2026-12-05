# The Yeti's Video Message — CTF Writeup

🇪🇸 [Leer en español](README.es.md)

| | |
|---|---|
| **Category** | Forensics / Steganography / Reversing |
| **Scope** | A single MP4 file (no target machine) |
| **Flag format** | `ABC-DEFGH` (not `THM{...}`) |
| **Techniques** | MP4 atom analysis, file polyglots, ELF header repair, Sokoban solving with BFS |

> ⚠️ The flag is redacted to respect the platform's rules. Follow the steps to get it yourself.

## TL;DR

The video plays normally, but there is a 7 KB `free` atom after the media data (`mdat`). It holds a riddle, a 64-byte ELF header written in hex, and x86-64 code. When you put that header over the first 64 bytes of the video, the file becomes a Linux executable: a terminal Sokoban game. Solve the puzzle and the final crate positions spell out the flag.

---

## 1. Surface-level analysis (nothing found)

```bash
ffprobe -hide_banner challenge.mp4
exiftool challenge.mp4
```

- 46 s, H.264 1920x1080 at 25 fps, AAC stereo audio
- `encoder: Lavf62.12.102` (produced by FFmpeg)

I also pulled frames every 3 seconds and boosted their contrast to check the dark background. I generated an audio spectrogram too. None of this turned up anything beyond a talking Yeti animation and normal speech.

```bash
ffmpeg -i challenge.mp4 -vf fps=1/3,scale=640:-1 frames/%02d.png
ffmpeg -i challenge.mp4 -lavfi showspectrumpic=s=1600x800 spectrogram.png
```

**Takeaway:** ffprobe and exiftool only report what a media player needs. Neither one looks for data stored outside the streams.

## 2. Walking the MP4 atom structure (the key step)

An MP4 file is a sequence of **atoms** (boxes). Each atom starts with a 4-byte big-endian size and a 4-byte type. [`scripts/mp4_atoms.py`](scripts/mp4_atoms.py) lists them:

```text
    offset  type          size
         0  ftyp            32   ← file type (normal)
        32  moov         36417   ← index / metadata (normal)
     36449  free             8   ← FFmpeg padding (normal)
     36457  mdat       9809438   ← audio/video data (normal)
   9845895  free          7487   ← ⚠️ SUSPICIOUS
```

**Why it stands out:** players skip `free` atoms, which makes them an ideal hiding spot. An 8-byte one is ordinary padding. A **7,487-byte `free` atom placed after `mdat`** is not something FFmpeg produces, and it leaves the video fully playable.

## 3. Extracting the hidden payload

```bash
python3 scripts/extract_tail.py challenge.mp4 tail.bin
strings -n 4 tail.bin | head -40
```

The payload contains:

1. **A riddle:**
   > *A video I leave for the fools who ascend,*
   > *but films become fangs when the first bytes you bend.*
   > *Strike the head from the reel, sixty-four runes overwrite,*
   > *and the elf beneath wakes to greet you tonight.*
2. **A hex string** that begins with `7f454c46`, which is `\x7fELF`, the magic number of a Linux executable.
3. **Raw x86-64 machine code.** You can spot it from function-prologue fragments such as `AWAVI` and from `syscall` opcodes (`0f 05`).

**Reading the riddle:** "strike the head" means replace the file header. "Sixty-four runes overwrite" means overwrite **64 bytes**, the size of an ELF64 header. "The elf beneath wakes" means the file turns into an **ELF** binary.

## 4. Rebuilding the executable (polyglot file)

```bash
python3 scripts/patch_elf.py challenge.mp4 yeti.elf
file yeti.elf
readelf -h -l yeti.elf
```

```text
yeti.elf: ELF 64-bit LSB executable, x86-64, statically linked, no section header
LOAD  Offset 0x0  VirtAddr 0x400000  FileSiz 0x9659c6 (= the whole file)  Flags R E
Entry point 0xd63e16  → file offset 0x963e16 (inside the hidden 'free' atom)
```

One `PT_LOAD` segment maps the **entire file** into memory, and the entry point lands in the code hidden in the trailing atom. The video data is simply loaded along with it.

## 5. Running it: a Sokoban game

> 🧪 Run unknown binaries only inside an isolated VM or container.

```bash
chmod +x yeti.elf && ./yeti.elf
```

```text
            BCD FGHIJ          ← letter tiles
     ..B.C#D##A.               ← crates A B C D
            @                  ← player

To get the flag, push crates A B C D onto letter tiles.
Their final positions must ascend from left to right.
```

Map transcribed from the ANSI output (`#` wall, `T` tile, `@` player):

```text
##TTT#TTTTT#
#..#......##
#.B.C#D##A.#
#.#........#
#...#@.#####
```

## 6. Solving the puzzle with BFS

[`scripts/solve_sokoban.py`](scripts/solve_sokoban.py) runs a breadth-first search over (player position, crate positions). It stops when all four crates are on the tile row in the order A < B < C < D.

```text
states explored: 14567280
crate columns A-D: (38, 40, 43, 44)  moves: 127
```

Only **one** final arrangement is valid, so the flag is unique.

## 7. Feeding the solution to the game

The game reads raw keystrokes from a TTY, so [`scripts/play.py`](scripts/play.py) drives it through a pseudo-terminal and renders the final screen with `pyte`.

```bash
pip install pyte
python3 scripts/play.py ./yeti.elf <moves-from-step-6>
```

Once the puzzle is solved, the map walls disappear. Read the tile row left to right, with each crate's letter replacing the tile it sits on. That gives the flag in `ABC-DEFGH` format:

```text
Flag: XXX-XXXXX   (redacted)
```

Gotcha: if you send keys faster than the game's redraw loop, it drops moves. A delay of about 120 ms per key works.

---

## Lessons for blue teams / SOC

- **Look for data after the logical end of a file:** after `mdat` in MP4, after `FFD9` in JPEG, after `IEND` in PNG, or before the central directory in ZIP. Comparing a file's real size with the size its format implies is a quick way to find hidden payloads.
- **Polyglot files** are valid in two formats at the same time. A one-line header swap is enough to turn a harmless-looking video into an executable. Real malware uses the same trick to slip payloads past filters that only check extensions or MIME types.
- **Useful tooling:** `binwalk`, `xxd`/`tail -c`, `strings`, `mp4dump` (Bento4), `MP4Box -info` (GPAC), `readelf`, and YARA rules that match `\x7fELF` at non-zero offsets.

## Repository layout

```text
.
├── README.md            # this writeup (English)
├── README.es.md         # Spanish version
└── scripts/
    ├── mp4_atoms.py     # list MP4 atoms
    ├── extract_tail.py  # dump the hidden trailing atom
    ├── patch_elf.py     # overwrite the first 64 bytes with the ELF header
    ├── solve_sokoban.py # BFS solver
    └── play.py          # drive the game through a PTY and render the result
```

*Writeup by **astra**.*
