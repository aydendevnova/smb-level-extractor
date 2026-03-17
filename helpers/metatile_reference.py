#!/usr/bin/env python3
"""
Generate a metatile reference sheet from Super Mario Bros.

Extracts every unique metatile across all levels and renders them at 3x scale
with hex IDs labeled, grouped by area type.

Usage: python3 metatile_reference.py
  Requires data/ files from extract_rom.py.

Output: data/metatile_reference.png
"""

import pathlib
import sys

import numpy as np
import PIL.Image
import PIL.ImageDraw
import PIL.ImageFont

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from extraction import smblvlextract
from extraction.smblvlextract import SymbolFile, load_level, load_tile, _render_metatile, \
    _execute_subroutine, _load_palette, _WORKING_RAM_SIZE

from py65emu.cpu import CPU
from py65emu.mmu import MMU

GRAYSCALE_MAP = np.array([[0, 0, 0], [85, 85, 85], [170, 170, 170], [255, 255, 255]], dtype=np.uint8)


SCALE = 3
TILE_SIZE = 16
CELL_SIZE = TILE_SIZE * SCALE
LABEL_HEIGHT = 16
CELL_TOTAL = CELL_SIZE + LABEL_HEIGHT
COLS_PER_ROW = 16
PADDING = 4
SECTION_GAP = 24

AREA_TYPE_NAMES = {0: "Water", 1: "Overworld", 2: "Underground", 3: "Castle"}

ALL_LEVELS = [
    (w, a) for w in range(1, 9) for a in range(1, 5)
]


def get_area_type(stage, prg_rom, sf):
    """Get area type for a level by partially initializing the CPU."""
    mmu = MMU([
        (0x0, _WORKING_RAM_SIZE, False, []),
        (0x8000, 0x10000, True, list(prg_rom))
    ])
    cpu = CPU(mmu, 0x0)
    w, a = stage
    mmu.write(sf['WORLDNUMBER'], w - 1)
    mmu.write(sf['AREANUMBER'], a - 1)
    _execute_subroutine(cpu, sf['LOADAREAPOINTER'])
    mmu.write(sf['HALFWAYPAGE'], 0)
    mmu.write(sf['ALTENTRANCECONTROL'], 0)
    mmu.write(sf['PRIMARYHARDMODE'], 0)
    mmu.write(sf['OPERMODE_TASK'], 0)
    _execute_subroutine(cpu, sf['INITIALIZEAREA'])
    return mmu.read(sf['AREATYPE'])


def render_metatile_raw(mmu, chr_rom, mtile):
    """Render a metatile as grayscale from raw 2-bit CHR data (no palette)."""
    palette_num = mtile >> 6
    palette_idx = mtile & 0b111111

    sf = smblvlextract.sym_file
    high_addr = mmu.read(sf['METATILEGRAPHICS_HIGH'] + palette_num)
    low_addr = mmu.read(sf['METATILEGRAPHICS_LOW'] + palette_num)
    addr = (high_addr << 8 | low_addr) + palette_idx * 4

    t = np.vstack([np.hstack([load_tile(chr_rom, mmu.read(addr + c * 2 + r))
                              for c in range(2)]) for r in range(2)])
    return GRAYSCALE_MAP[t]


def collect_metatiles(prg_rom, chr_rom, sf, nes_palette):
    """Extract all unique metatiles across all levels, grouped by area type."""
    area_metatiles = {}
    area_metatiles_raw = {}

    for stage in ALL_LEVELS:
        try:
            area_type = get_area_type(stage, prg_rom, sf)
            level, mtiles = load_level(stage, prg_rom, chr_rom, sf, nes_palette)
        except Exception as e:
            print(f"  Skipping {stage[0]}-{stage[1]}: {e}")
            continue

        print(f"  {stage[0]}-{stage[1]}: {AREA_TYPE_NAMES.get(area_type, '?')} "
              f"({len(set(level.flatten()))} metatiles)")

        if area_type not in area_metatiles:
            area_metatiles[area_type] = {}
            area_metatiles_raw[area_type] = {}

        # Re-create MMU for raw rendering (need access to metatile graphics tables)
        mmu = MMU([
            (0x0, _WORKING_RAM_SIZE, False, []),
            (0x8000, 0x10000, True, list(prg_rom))
        ])
        cpu = CPU(mmu, 0x0)
        w, a = stage
        mmu.write(sf['WORLDNUMBER'], w - 1)
        mmu.write(sf['AREANUMBER'], a - 1)
        _execute_subroutine(cpu, sf['LOADAREAPOINTER'])
        mmu.write(sf['HALFWAYPAGE'], 0)
        mmu.write(sf['ALTENTRANCECONTROL'], 0)
        mmu.write(sf['PRIMARYHARDMODE'], 0)
        mmu.write(sf['OPERMODE_TASK'], 0)
        _execute_subroutine(cpu, sf['INITIALIZEAREA'])

        for mtile_id, rendered in mtiles.items():
            if mtile_id not in area_metatiles[area_type]:
                area_metatiles[area_type][mtile_id] = rendered
                area_metatiles_raw[area_type][mtile_id] = render_metatile_raw(mmu, chr_rom, mtile_id)

    return area_metatiles, area_metatiles_raw


def render_section(metatiles):
    """Render a grid of metatile tiles with hex labels."""
    sorted_ids = sorted(metatiles.keys())
    n = len(sorted_ids)
    rows = (n + COLS_PER_ROW - 1) // COLS_PER_ROW

    width = COLS_PER_ROW * (CELL_SIZE + PADDING) + PADDING
    height = rows * (CELL_TOTAL + PADDING) + PADDING

    img = PIL.Image.new("RGB", (width, height), (32, 32, 32))
    draw = PIL.ImageDraw.Draw(img)

    try:
        font = PIL.ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 11)
    except (OSError, IOError):
        font = PIL.ImageFont.load_default()

    for i, mtile_id in enumerate(sorted_ids):
        col = i % COLS_PER_ROW
        row = i // COLS_PER_ROW

        x = PADDING + col * (CELL_SIZE + PADDING)
        y = PADDING + row * (CELL_TOTAL + PADDING)

        tile_arr = metatiles[mtile_id].astype(np.uint8)
        tile_img = PIL.Image.fromarray(tile_arr)
        tile_img = tile_img.resize((CELL_SIZE, CELL_SIZE), PIL.Image.NEAREST)

        draw.rectangle([x - 1, y - 1, x + CELL_SIZE, y + CELL_SIZE], outline=(80, 80, 80))
        img.paste(tile_img, (x, y))
#  label = f"{mtile_id:02X}"
        label = str(mtile_id)
        bbox = font.getbbox(label)
        tw = bbox[2] - bbox[0]
        lx = x + (CELL_SIZE - tw) // 2
        ly = y + CELL_SIZE + 2
        draw.text((lx, ly), label, fill=(220, 220, 220), font=font)

    return img


def build_reference_sheet(area_metatiles):
    """Combine all area type sections into one image."""
    try:
        title_font = PIL.ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 14)
    except (OSError, IOError):
        title_font = PIL.ImageFont.load_default()

    sections = []
    for area_type in sorted(area_metatiles.keys()):
        name = AREA_TYPE_NAMES.get(area_type, f"Type {area_type}")
        count = len(area_metatiles[area_type])
        section_img = render_section(area_metatiles[area_type])
        sections.append((name, count, section_img))

    if not sections:
        print("Error: no metatiles collected")
        return None

    max_width = max(s[2].width for s in sections)
    total_height = sum(s[2].height + SECTION_GAP + 20 for s in sections) + SECTION_GAP

    sheet = PIL.Image.new("RGB", (max_width, total_height), (24, 24, 24))
    draw = PIL.ImageDraw.Draw(sheet)

    y_offset = SECTION_GAP // 2
    for name, count, section_img in sections:
        header = f"{name} ({count} metatiles)"
        draw.text((PADDING, y_offset), header, fill=(255, 200, 100), font=title_font)
        y_offset += 20
        sheet.paste(section_img, (0, y_offset))
        y_offset += section_img.height + SECTION_GAP

    return sheet


if __name__ == "__main__":
    script_dir = pathlib.Path(__file__).resolve().parent
    rom_dir = script_dir.parent / "extraction" / "output"

    with open(rom_dir / "prg-rom.bin", "rb") as f:
        prg_rom = f.read()
    sf = SymbolFile(str(rom_dir / "smb.sym"))
    with open(rom_dir / "chr-rom.bin", "rb") as f:
        chr_rom = f.read()
    with open(rom_dir / "ntscpalette.pal", "rb") as f:
        nes_palette = np.array(list(f.read())).reshape(64, 3)

    # _render_metatile uses sym_file as a module-level global
    smblvlextract.sym_file = sf

    print("Collecting metatiles from all 32 levels...")
    area_metatiles, area_metatiles_raw = collect_metatiles(prg_rom, chr_rom, sf, nes_palette)

    for area_type in sorted(area_metatiles.keys()):
        name = AREA_TYPE_NAMES.get(area_type, f"Type {area_type}")
        print(f"  {name}: {len(area_metatiles[area_type])} unique metatiles")

    print("Rendering reference sheets...")
    sheet = build_reference_sheet(area_metatiles)
    if sheet:
        out_path = script_dir / "metatile_reference.png"
        sheet.save(str(out_path))
        print(f"Saved to {out_path} ({sheet.width}x{sheet.height})")

    sheet_raw = build_reference_sheet(area_metatiles_raw)
    if sheet_raw:
        out_path = script_dir / "metatile_reference_raw.png"
        sheet_raw.save(str(out_path))
        print(f"Saved to {out_path} ({sheet_raw.width}x{sheet_raw.height})")
