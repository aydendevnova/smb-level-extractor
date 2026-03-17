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

SKIP_STANDALONE = {(1, 3), (2, 3), (4, 3), (7, 3)}

RENAME_MAP = {
    (1, 4): "1-3",
    (1, 5): "1-4",
    (2, 4): "2-3",
    (2, 5): "2-4",
    (4, 4): "4-3",
    (4, 5): "4-4",
    (7, 4): "7-3",
    (7, 5): "7-4",
}

EXTRA_LEVELS = [(1, 5), (2, 5), (4, 5), (7, 5)]

# fmt: off
FLAG_SECTION = [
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
FLAG_SECTION_COLS = 35
# fmt: on

EXTRA_AREAS_MAP = {
    "1-1": [("Bonus Room",   0xc2,    0,   32)],
    "1-2": [
        ("Underground",  (1, 3), None, None),
        ("Flag Section", "__FLAG__", None, None, True),
    ],
    "2-1": [("Bonus Room",   0xc2,   64,   96)],
    "2-2": [
        ("Water Level",  (2, 3), None, None),
        ("Flag Section", "__FLAG__", None, None, True),
    ],
    "4-1": [("Bonus Room",   0xc2,   96,  128)],
    "4-2": [
        ("Underground",  (4, 3), None, None),
        ("Bonus Room",   0xc2,   32,   64),
        ("Warp Zone",    0x2f,   None, None, True),
        ("Flag Section", "__FLAG__", None, None, True),
    ],
    "6-2": [
        ("Water Level",  0x00,  None, None),
        ("Bonus Room",   0xc2,    0,   32),
    ],
    "7-1": [("Bonus Room",   0xc2,  128,  160)],
    "7-2": [
        ("Water Level",  (7, 3), None, None),
        ("Flag Section", "__FLAG__", None, None, True),
    ],
    "8-4": [("Water Section", 0x02,  None, None)],
}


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


def extract_all(prg_rom, chr_rom, sf, nes_palette, levels_dir, images_dir=None):
    """Extract all level grids → JSON, optionally render level images.

    Returns dict of {key: level_data} for all extracted levels.
    """
    smblvlextract.sym_file = sf

    source_cache = {}

    def _cache_stage(stage):
        cache_key = stage if not isinstance(stage, list) else tuple(stage)
        if cache_key in source_cache:
            return
        try:
            area_type = _get_area_type_for_stage(stage, prg_rom, sf)
            level, mtiles = load_level(stage, prg_rom, chr_rom, sf, nes_palette)
            grid = level.tolist()
            rows, cols = level.shape
            source_cache[cache_key] = {
                "area_type": area_type,
                "area_type_name": AREA_TYPE_NAMES.get(area_type, f"type_{area_type}"),
                "rows": rows,
                "cols": cols,
                "grid": grid,
                "_level": level,
                "_mtiles": mtiles,
            }
            label = f"0x{stage:02x}" if isinstance(stage, int) else f"{stage[0]}-{stage[1]}"
            print(f"  source {label}: {AREA_TYPE_NAMES.get(area_type, '?')} — "
                  f"{cols}x{rows}")
        except Exception as e:
            label = f"0x{stage:02x}" if isinstance(stage, int) else f"{stage[0]}-{stage[1]}"
            print(f"  Skipping source {label}: {e}")

    for level_key, extra_list in EXTRA_AREAS_MAP.items():
        for entry in extra_list:
            if entry[1] != "__FLAG__":
                _cache_stage(entry[1])

    results = {}
    for stage in ALL_LEVELS + EXTRA_LEVELS:
        if stage in SKIP_STANDALONE:
            print(f"  {stage[0]}-{stage[1]}: skipped (extra area only)")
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

        areas = [{
            "name": "Main",
            "area_type": area_type,
            "area_type_name": AREA_TYPE_NAMES.get(area_type, f"type_{area_type}"),
            "rows": rows,
            "cols": cols,
            "grid": grid,
        }]

        merged_mtiles = dict(mtiles)

        if key in EXTRA_AREAS_MAP:
            for entry in EXTRA_AREAS_MAP[key]:
                area_name, sub_stage = entry[0], entry[1]
                col_start, col_end = entry[2], entry[3]
                append_to_main = entry[4] if len(entry) > 4 else False

                if sub_stage == "__FLAG__":
                    piece = [row[:] for row in FLAG_SECTION]
                    piece_cols = FLAG_SECTION_COLS
                else:
                    cache_key = sub_stage if not isinstance(sub_stage, list) else tuple(sub_stage)
                    if cache_key not in source_cache:
                        continue
                    src = source_cache[cache_key]
                    if col_start is not None and col_end is not None:
                        piece = _slice_grid(src["grid"], col_start, col_end)
                        piece_cols = col_end - col_start
                    else:
                        piece = src["grid"]
                        piece_cols = src["cols"]

                if append_to_main:
                    main = areas[0]
                    main["grid"] = [r1 + r2 for r1, r2 in zip(main["grid"], piece)]
                    main["cols"] += piece_cols
                    if sub_stage != "__FLAG__":
                        merged_mtiles.update(src["_mtiles"])
                    print(f"    + {area_name} appended to Main (now {main['cols']}x{main['rows']})")
                else:
                    sub_area_type = src["area_type"] if sub_stage != "__FLAG__" else area_type
                    sub_area_name = src["area_type_name"] if sub_stage != "__FLAG__" else AREA_TYPE_NAMES.get(area_type)
                    areas.append({
                        "name": area_name,
                        "area_type": sub_area_type,
                        "area_type_name": sub_area_name,
                        "rows": src["rows"],
                        "cols": piece_cols,
                        "grid": piece,
                    })
                    print(f"    + {area_name} ({sub_area_name}, {piece_cols}x{src['rows']})")

                    if images_dir and sub_stage != "__FLAG__":
                        safe = area_name.lower().replace(" ", "_")
                        sub_level = src["_level"]
                        sub_mtiles = src["_mtiles"]
                        if col_start is not None and col_end is not None:
                            sub_level = sub_level[:, col_start:col_end]
                        _save_image(sub_level, sub_mtiles, images_dir / f"{key}_{safe}.png")

        # Render main area image after all appends, filling in any missing tiles
        if images_dir:
            final_grid = np.array(areas[0]["grid"])
            missing = set(int(v) for v in final_grid.flatten()) - set(merged_mtiles.keys())
            if missing:
                extra = _render_missing_metatiles(
                    stage, prg_rom, chr_rom, sf, nes_palette, missing)
                merged_mtiles.update(extra)
            _save_image(final_grid, merged_mtiles, images_dir / f"{key}.png")

        results[key] = {"areas": areas}

    levels_dir.mkdir(parents=True, exist_ok=True)
    for key, data in results.items():
        out_path = levels_dir / f"{key}.json"
        with open(out_path, "w") as f:
            json.dump(data, f)

    print(f"\nSaved {len(results)} levels to {levels_dir}/")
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
