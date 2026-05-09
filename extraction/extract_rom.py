#!/usr/bin/env python3
"""
Extract PRG-ROM, CHR-ROM, NES palette, and symbol file from smb.nes
for use with smblvlextract.py.

Usage: python3 extract_rom.py [path_to_rom]
  Defaults to smb.nes in the same directory.

Outputs (in data/):
  prg-rom.bin      - 32KB PRG-ROM
  chr-rom.bin      - 8KB CHR-ROM
  ntscpalette.pal  - 64-color NES NTSC palette (192 bytes)
  smb.sym          - x816-format symbol file for smblvlextract.py
"""

import os
import pathlib
import sys


INES_HEADER_SIZE = 16
PRG_BANK_SIZE = 16384
CHR_BANK_SIZE = 8192

# Standard NTSC 2C02 NES palette (64 colors, 3 bytes each = 192 bytes)
# Source: composite-direct palette values widely used in emulation
NTSC_PALETTE = bytes([
    0x66, 0x66, 0x66,  0x00, 0x2A, 0x88,  0x14, 0x12, 0xA7,  0x3B, 0x00, 0xA4,
    0x5C, 0x00, 0x7E,  0x6E, 0x00, 0x40,  0x6C, 0x06, 0x00,  0x56, 0x1D, 0x00,
    0x33, 0x35, 0x00,  0x0B, 0x48, 0x00,  0x00, 0x52, 0x00,  0x00, 0x4F, 0x08,
    0x00, 0x40, 0x4D,  0x00, 0x00, 0x00,  0x00, 0x00, 0x00,  0x00, 0x00, 0x00,
    0xAD, 0xAD, 0xAD,  0x15, 0x5F, 0xD9,  0x42, 0x40, 0xFF,  0x75, 0x27, 0xFE,
    0xA0, 0x1A, 0xCC,  0xB7, 0x1E, 0x7B,  0xB5, 0x31, 0x20,  0x99, 0x4E, 0x00,
    0x6B, 0x6D, 0x00,  0x38, 0x87, 0x00,  0x0C, 0x93, 0x00,  0x00, 0x8F, 0x32,
    0x00, 0x7C, 0x8D,  0x00, 0x00, 0x00,  0x00, 0x00, 0x00,  0x00, 0x00, 0x00,
    0xFF, 0xFE, 0xFF,  0x64, 0xB0, 0xFF,  0x92, 0x90, 0xFF,  0xC6, 0x76, 0xFF,
    0xF3, 0x6A, 0xFF,  0xFE, 0x6E, 0xCC,  0xFE, 0x81, 0x70,  0xEA, 0x9E, 0x22,
    0xBC, 0xBE, 0x00,  0x88, 0xD8, 0x00,  0x5C, 0xE4, 0x30,  0x45, 0xE0, 0x82,
    0x48, 0xCD, 0xDE,  0x4F, 0x4F, 0x4F,  0x00, 0x00, 0x00,  0x00, 0x00, 0x00,
    0xFF, 0xFE, 0xFF,  0xC0, 0xDF, 0xFF,  0xD3, 0xD2, 0xFF,  0xE8, 0xC8, 0xFF,
    0xFB, 0xC2, 0xFF,  0xFE, 0xC4, 0xEA,  0xFE, 0xCC, 0xC5,  0xF7, 0xD8, 0xA5,
    0xE4, 0xE5, 0x94,  0xCF, 0xEF, 0x96,  0xBD, 0xF4, 0xAB,  0xB3, 0xF3, 0xCC,
    0xB5, 0xEB, 0xF2,  0xB8, 0xB8, 0xB8,  0x00, 0x00, 0x00,  0x00, 0x00, 0x00,
])

# Symbol addresses for the US NTSC Super Mario Bros. ROM.
# Names match the doppelganger disassembly (gist.github.com/1wErt3r/4048722)
# which smblvlextract.py expects.
SYMBOLS = {
    # RAM variables
    "OPERMODE_TASK":        0x0772,
    "METATILEBUFFER":       0x06A1,
    "AREATYPE":             0x074E,
    "AREAPOINTER":          0x0750,
    "ALTENTRANCECONTROL":   0x0752,
    "HALFWAYPAGE":          0x075B,
    "WORLDNUMBER":          0x075F,
    "AREANUMBER":           0x0760,
    "PRIMARYHARDMODE":      0x076A,
    "HIDDEN1UPFLAG":        0x075D,
    # ROM data tables
    "VRAM_ADDRTABLE_LOW":   0x805A,
    "VRAM_ADDRTABLE_HIGH":  0x806D,
    "AREAPALETTE":          0x85BB,
    "BACKGROUNDCOLORS":     0x85CF,
    "METATILEGRAPHICS_LOW": 0x8B08,
    "METATILEGRAPHICS_HIGH":0x8B0C,
    # ROM subroutines
    "INITIALIZEAREA":       0x8FE4,
    "INCREMENTCOLUMNPOS":   0x92DB,
    "AREAPARSERCORE":       0x93FC,
    "LOADAREAPOINTER":      0x9C03,
}


def extract_rom(rom_path: str, out_dir: str):
    with open(rom_path, "rb") as f:
        data = f.read()

    if len(data) < INES_HEADER_SIZE:
        print("Error: file too small to be an iNES ROM", file=sys.stderr)
        sys.exit(1)

    magic = data[:4]
    if magic != b"NES\x1a":
        print("Error: not a valid iNES ROM (bad magic)", file=sys.stderr)
        sys.exit(1)

    prg_banks = data[4]
    chr_banks = data[5]
    prg_size = prg_banks * PRG_BANK_SIZE
    chr_size = chr_banks * CHR_BANK_SIZE

    print(f"iNES header: {prg_banks} PRG bank(s) ({prg_size} bytes), "
          f"{chr_banks} CHR bank(s) ({chr_size} bytes)")

    prg_start = INES_HEADER_SIZE
    chr_start = prg_start + prg_size

    if len(data) < chr_start + chr_size:
        print("Error: ROM file truncated", file=sys.stderr)
        sys.exit(1)

    prg_rom = data[prg_start:prg_start + prg_size]
    chr_rom = data[chr_start:chr_start + chr_size]

    os.makedirs(out_dir, exist_ok=True)

    prg_path = os.path.join(out_dir, "prg-rom.bin")
    chr_path = os.path.join(out_dir, "chr-rom.bin")
    pal_path = os.path.join(out_dir, "ntscpalette.pal")
    sym_path = os.path.join(out_dir, "smb.sym")

    with open(prg_path, "wb") as f:
        f.write(prg_rom)
    print(f"  PRG-ROM → {prg_path} ({len(prg_rom)} bytes)")

    with open(chr_path, "wb") as f:
        f.write(chr_rom)
    print(f"  CHR-ROM → {chr_path} ({len(chr_rom)} bytes)")

    with open(pal_path, "wb") as f:
        f.write(NTSC_PALETTE)
    print(f"  Palette → {pal_path} ({len(NTSC_PALETTE)} bytes)")

    with open(sym_path, "w") as f:
        for i, (name, addr) in enumerate(sorted(SYMBOLS.items(), key=lambda kv: kv[1])):
            f.write(f"{name} = ${addr:06X} ; <> {i}, statement #{i}\n")
    print(f"  Symbols → {sym_path} ({len(SYMBOLS)} symbols)")

    print(f"\nDone. To run the level extractor:")
    print(f"  python3 smblvlextract.py 1-1 {prg_path} {sym_path} {chr_path} output.png")


if __name__ == "__main__":
    script_dir = str(pathlib.Path(__file__).parent)
    rom_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(script_dir, "smb.nes")

    if not os.path.exists(rom_path):
        print(f"Error: ROM not found at {rom_path}", file=sys.stderr)
        print(f"Usage: {sys.argv[0]} [path_to_rom.nes]", file=sys.stderr)
        sys.exit(1)

    out_dir = os.path.join(script_dir, "output")
    extract_rom(rom_path, out_dir)
