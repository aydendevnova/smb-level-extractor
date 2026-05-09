#!/usr/bin/env python3
"""
SMB Level Extractor

Place smb.nes in this directory and run:
    python3 main.py

Outputs:
    output/levels/*.json  — metatile grids + entity placement data
    output/images/*.png   — rendered level tile images
"""

import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent
ROM_PATH = ROOT / "smb.nes"
ROM_OUTPUT = ROOT / "extraction" / "output"
LEVELS_DIR = ROOT / "output" / "levels"
IMAGES_DIR = ROOT / "output" / "images"


def ensure_rom_extracted():
    needed = ["prg-rom.bin", "chr-rom.bin", "ntscpalette.pal", "smb.sym"]
    if all((ROM_OUTPUT / f).exists() for f in needed):
        print("ROM data already extracted.")
        return

    if not ROM_PATH.exists():
        print(f"Error: place smb.nes in {ROOT}", file=sys.stderr)
        sys.exit(1)

    from extraction.extract_rom import extract_rom
    extract_rom(str(ROM_PATH), str(ROM_OUTPUT))


def load_rom_data():
    from extraction.smblvlextract import SymbolFile

    with open(ROM_OUTPUT / "prg-rom.bin", "rb") as f:
        prg_rom = f.read()
    sf = SymbolFile(str(ROM_OUTPUT / "smb.sym"))
    with open(ROM_OUTPUT / "chr-rom.bin", "rb") as f:
        chr_rom = f.read()
    with open(ROM_OUTPUT / "ntscpalette.pal", "rb") as f:
        nes_palette = np.array(list(f.read())).reshape(64, 3)

    return prg_rom, chr_rom, sf, nes_palette


def main():
    print("=== SMB Level Extractor ===\n")

    ensure_rom_extracted()
    prg_rom, chr_rom, sf, nes_palette = load_rom_data()

    print("\n--- Extracting level grids & rendering images ---")
    from extraction.extract_levels import extract_all as extract_levels
    extract_levels(prg_rom, chr_rom, sf, nes_palette, LEVELS_DIR, IMAGES_DIR)

    print("\n--- Extracting entities ---")
    from extraction.extract_entities import extract_all as extract_entities
    extract_entities(prg_rom, sf, LEVELS_DIR)

    print("\nDone. Output in output/levels/ and output/images/")


if __name__ == "__main__":
    main()
