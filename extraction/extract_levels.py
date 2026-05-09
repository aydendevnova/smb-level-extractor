#!/usr/bin/env python3
"""
Extract metatile grids for all SMB levels as JSON arrays.

Can be run standalone or imported and called via extract_all().
"""

import json
import pathlib

import numpy as np

from . import smblvlextract
from .smblvlextract import SymbolFile, load_level, render_level, \
    _execute_subroutine, _NESMirroredMMU, _render_metatile, _load_palette

from py65emu.cpu import CPU

import PIL.Image


ALL_LEVELS = [(w, a) for w in range(1, 9) for a in range(1, 5)]

AREA_TYPE_NAMES = {0: "water", 1: "overworld", 2: "underground", 3: "castle"}

# These stages are just brief overworld pipe entrances (the transition screen)
SKIP_STAGES = {(1, 2), (2, 2), (4, 2), (7, 2)}

RENAME_MAP = {
    (1, 3): "1-2",
    (1, 4): "1-3",
    (1, 5): "1-4",
    (2, 3): "2-2",
    (2, 4): "2-3",
    (2, 5): "2-4",
    (4, 3): "4-2",
    (4, 4): "4-3",
    (4, 5): "4-4",
    (7, 3): "7-2",
    (7, 4): "7-3",
    (7, 5): "7-4",
}

EXTRA_LEVELS = [(1, 5), (2, 5), (4, 5), (7, 5)]

# Bonus areas A-K: exported as standalone files
BONUS_AREAS = {
    "bonus-a": {
        "description": "Underground coins",
        "stage": 0xc2, "col_start": 0, "col_end": 32,
    },
    "bonus-b": {
        "description": "Underground coins",
        "stage": 0xc2, "col_start": 32, "col_end": 64,
    },
    "bonus-c": {
        "description": "Underground coins",
        "stage": 0xc2, "col_start": 64, "col_end": 96,
    },
    "bonus-d": {
        "description": "Underground coins",
        "stage": 0xc2, "col_start": 96, "col_end": 128,
    },
    "bonus-e": {
        "description": "Underground coins",
        "stage": 0xc2, "col_start": 128, "col_end": 160,
    },
    "bonus-f": {
        "description": "Underwater area",
        "stage": 0x00, "col_start": None, "col_end": None,
    },
    "bonus-g": {
        "description": "Underwater area (smaller platforms)",
        "stage": 0x02, "col_start": None, "col_end": None,
    },
    "bonus-h": {
        "description": "Cloud area",
        "stage": 0x2b, "col_start": None, "col_end": None,
    },
    "bonus-i": {
        "description": "Cloud area",
        "stage": 0x34, "col_start": None, "col_end": None,
    },
    "bonus-j": {
        "description": "Warp to worlds 6, 7, and 8",
        "stage": 0x2f, "col_start": None, "col_end": None,
    },
    "bonus-k": {
        "description": "Cloud area (smaller platforms)",
        "stage": 0x34, "col_start": None, "col_end": None,
    },
}

# Misc shared areas (extracted from ROM)
MISC_AREAS = {
    "misc-underground-transition": {
        "description": "Underground level transition",
        "stage": (1, 2), "col_start": None, "col_end": None,
    },
}

# The underground end-of-level / flag section is not stored in ROM area data.
# The game constructs it dynamically at runtime. This is manually defined.
# fmt: off
FLAG_SECTION_GRID = [
    [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,36,0,0,0,0,0,0,0,0,0,0,0,0,128,129,130],
    [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,37,0,128,129,130,0,0,0,0,0,0,0,0,131,132,133],
    [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,37,0,131,132,133,0,0,0,0,0,0,0,0,0,0,0],
    [0,0,0,0,0,0,0,0,0,97,97,0,0,0,0,0,0,0,0,37,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
    [0,0,0,0,0,0,0,0,97,97,97,0,0,0,0,0,0,0,0,37,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
    [0,0,0,0,0,0,0,97,97,97,97,0,0,0,0,0,0,0,0,37,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
    [0,0,0,0,0,0,97,97,97,97,97,0,0,0,0,0,0,0,0,37,0,0,0,0,69,69,69,0,0,0,0,0,0,0,0],
    [0,0,0,0,0,97,97,97,97,97,97,0,0,0,0,0,0,0,0,37,0,0,0,0,70,71,72,0,0,0,0,0,0,0,0],
    [0,0,0,0,97,97,97,97,97,97,97,0,0,0,0,7,0,0,0,37,0,0,0,69,73,73,73,69,0,0,0,0,0,0,0],
    [18,19,0,97,97,97,97,97,97,97,97,0,0,0,5,6,8,0,0,37,0,0,0,71,71,74,71,71,0,0,7,0,0,0,0],
    [20,21,97,97,97,97,97,97,97,97,97,0,0,5,6,10,9,8,0,97,0,0,0,71,71,75,82,71,4,5,6,8,0,0,0],
    [84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84],
    [84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84,84],
]
# fmt: on


def _make_mmu(prg_rom):
    return _NESMirroredMMU([
        (0x0, 0x800, False, []),
        (0x8000, 0x10000, True, list(prg_rom))
    ])


def get_area_type(stage, prg_rom, sf):
    mmu = _make_mmu(prg_rom)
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


def get_area_type_for_pointer(area_pointer, prg_rom, sf):
    mmu = _make_mmu(prg_rom)
    cpu = CPU(mmu, 0x0)
    mmu.write(sf['AREAPOINTER'], area_pointer)
    mmu.write(sf['HALFWAYPAGE'], 0)
    mmu.write(sf['ALTENTRANCECONTROL'], 0)
    mmu.write(sf['PRIMARYHARDMODE'], 0)
    mmu.write(sf['OPERMODE_TASK'], 0)
    _execute_subroutine(cpu, sf['INITIALIZEAREA'])
    return mmu.read(sf['AREATYPE'])


def _get_area_type_for_stage(stage, prg_rom, sf):
    if isinstance(stage, tuple):
        return get_area_type(stage, prg_rom, sf)
    return get_area_type_for_pointer(stage, prg_rom, sf)


def _slice_grid(grid, col_start, col_end):
    return [row[col_start:col_end] for row in grid]


def _extract_area(stage, col_start, col_end, prg_rom, chr_rom, sf, nes_palette):
    """Extract a single area's grid and metadata. Returns (data_dict, mtiles) or None."""
    try:
        area_type = _get_area_type_for_stage(stage, prg_rom, sf)
        level, mtiles = load_level(stage, prg_rom, chr_rom, sf, nes_palette)

        if col_start is not None and col_end is not None:
            level = level[:, col_start:col_end]

        grid = level.tolist()
        rows, cols = level.shape

        data = {
            "area_type": area_type,
            "area_type_name": AREA_TYPE_NAMES.get(area_type, f"type_{area_type}"),
            "rows": rows,
            "cols": cols,
            "grid": grid,
        }
        return data, level, mtiles
    except Exception as e:
        return None, None, None, e


def extract_all(prg_rom, chr_rom, sf, nes_palette, levels_dir, images_dir=None):
    """Extract all level grids → JSON, optionally render level images.

    Returns dict of {key: level_data} for all extracted levels.
    """
    smblvlextract.sym_file = sf

    results = {}

    # --- Extract main levels ---
    print("  Extracting levels...")
    for stage in ALL_LEVELS + EXTRA_LEVELS:
        if stage in SKIP_STAGES:
            continue
        key = RENAME_MAP.get(stage, f"{stage[0]}-{stage[1]}")
        try:
            area_type = get_area_type(stage, prg_rom, sf)
            level, mtiles = load_level(stage, prg_rom, chr_rom, sf, nes_palette)
        except Exception as e:
            print(f"  Skipping {key}: {e}")
            continue

        grid = level.tolist()
        rows, cols = level.shape
        print(f"  {key}: {AREA_TYPE_NAMES.get(area_type, '?')} — {cols}x{rows} "
              f"({len(set(level.flatten()))} unique metatiles)")

        level_data = {
            "area_type": area_type,
            "area_type_name": AREA_TYPE_NAMES.get(area_type, f"type_{area_type}"),
            "rows": rows,
            "cols": cols,
            "grid": grid,
        }

        if images_dir:
            _save_image(level, mtiles, images_dir / f"{key}.png")

        results[key] = level_data

    # --- Extract bonus areas ---
    print("\n  Extracting bonus areas...")
    for key, info in BONUS_AREAS.items():
        stage = info["stage"]
        col_start, col_end = info["col_start"], info["col_end"]
        label = f"0x{stage:02x}" if isinstance(stage, int) else str(stage)

        try:
            area_type = _get_area_type_for_stage(stage, prg_rom, sf)
            level, mtiles = load_level(stage, prg_rom, chr_rom, sf, nes_palette)

            if col_start is not None and col_end is not None:
                level = level[:, col_start:col_end]

            grid = level.tolist()
            rows, cols = level.shape
            print(f"  {key}: {info['description']} — {cols}x{rows}")

            level_data = {
                "description": info["description"],
                "area_type": area_type,
                "area_type_name": AREA_TYPE_NAMES.get(area_type, f"type_{area_type}"),
                "rows": rows,
                "cols": cols,
                "grid": grid,
            }

            if images_dir:
                _save_image(level, mtiles, images_dir / f"{key}.png")

            results[key] = level_data

        except Exception as e:
            print(f"  {key}: FAILED ({label}) — {e}")

    # --- Extract misc areas ---
    print("\n  Extracting misc areas...")
    for key, info in MISC_AREAS.items():
        stage = info["stage"]
        col_start, col_end = info["col_start"], info["col_end"]
        label = str(stage)

        try:
            area_type = _get_area_type_for_stage(stage, prg_rom, sf)
            level, mtiles = load_level(stage, prg_rom, chr_rom, sf, nes_palette)

            if col_start is not None and col_end is not None:
                level = level[:, col_start:col_end]

            grid = level.tolist()
            rows, cols = level.shape
            print(f"  {key}: {info['description']} — {cols}x{rows}")

            level_data = {
                "description": info["description"],
                "area_type": area_type,
                "area_type_name": AREA_TYPE_NAMES.get(area_type, f"type_{area_type}"),
                "rows": rows,
                "cols": cols,
                "grid": grid,
            }

            if images_dir:
                _save_image(level, mtiles, images_dir / f"{key}.png")

            results[key] = level_data

        except Exception as e:
            print(f"  {key}: FAILED ({label}) — {e}")

    # Underground end of level (hardcoded — game builds this dynamically)
    eol_key = "misc-underground-end"
    eol_rows = len(FLAG_SECTION_GRID)
    eol_cols = len(FLAG_SECTION_GRID[0])
    results[eol_key] = {
        "description": "Underground end of level",
        "area_type": 1,
        "area_type_name": "overworld",
        "rows": eol_rows,
        "cols": eol_cols,
        "grid": FLAG_SECTION_GRID,
    }
    print(f"  {eol_key}: Underground end of level — {eol_cols}x{eol_rows} (hardcoded)")

    # --- Save all to JSON ---
    levels_dir.mkdir(parents=True, exist_ok=True)
    for key, data in results.items():
        out_path = levels_dir / f"{key}.json"
        with open(out_path, "w") as f:
            json.dump(data, f)

    print(f"\nSaved {len(results)} areas to {levels_dir}/")
    return results


def _render_missing_metatiles(stage, prg_rom, chr_rom, sf, nes_palette, needed_ids):
    """Render specific metatile IDs using a stage's palette context."""
    mmu = _make_mmu(prg_rom)
    cpu = CPU(mmu, 0x0)

    if isinstance(stage, tuple):
        w, a = stage
        mmu.write(sf['WORLDNUMBER'], w - 1)
        mmu.write(sf['AREANUMBER'], a - 1)
        _execute_subroutine(cpu, sf['LOADAREAPOINTER'])
    else:
        mmu.write(sf['AREAPOINTER'], stage)

    mmu.write(sf['HALFWAYPAGE'], 0)
    mmu.write(sf['ALTENTRANCECONTROL'], 0)
    mmu.write(sf['PRIMARYHARDMODE'], 0)
    mmu.write(sf['OPERMODE_TASK'], 0)
    _execute_subroutine(cpu, sf['INITIALIZEAREA'])

    palette = _load_palette(mmu, sf, nes_palette)

    rendered = {}
    for mtile_id in needed_ids:
        try:
            rendered[mtile_id] = _render_metatile(mmu, chr_rom, mtile_id, palette)
        except Exception:
            pass
    return rendered


def _render_safe(level, mtiles):
    """Like render_level but skips metatile IDs missing from the dict."""
    sample = next(iter(mtiles.values()))
    tile_h, tile_w = sample.shape[:2]
    ndim = len(sample.shape)
    blank = np.zeros((tile_h, tile_w, 3)) if ndim == 3 else np.zeros((tile_h, tile_w))

    return np.vstack([
        np.hstack([mtiles.get(int(mtile), blank) for mtile in row])
        for row in level
    ])


def _save_image(level, mtiles, path):
    """Render a level grid to a PNG file."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        img_array = _render_safe(level, mtiles).astype(np.uint8)
        img = PIL.Image.fromarray(img_array)
        img.save(str(path))
    except Exception as e:
        print(f"    image error ({path.name}): {e}")
