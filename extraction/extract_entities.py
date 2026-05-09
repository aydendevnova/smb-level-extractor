#!/usr/bin/env python3
"""
Extract enemy/entity placement data for all SMB levels.

Reads actor data tables directly from PRG-ROM using CPU emulation.
Entity data is embedded into each level's existing JSON.
"""

import json
import pathlib

from . import smblvlextract
from .smblvlextract import SymbolFile, _execute_subroutine, _NESMirroredMMU

from py65emu.cpu import CPU


COURSE_ACTOR_PAGES    = 0x9CE0
COURSE_ACTOR_ADDR_LO  = 0x9CE4
COURSE_ACTOR_ADDR_HI  = 0x9D06
COURSE_PAGE_OFFSET    = 0x074F

ACTOR_NAMES = {
    0:  "koopa_green",
    2:  "buzzy_beetle",
    3:  "koopa_red",
    5:  "hammer_bro",
    6:  "goomba",
    7:  "blooper",
    8:  "bullet_swarm",
    10: "cheep_grey",
    11: "cheep_red",
    12: "podoboo",
    13: "piranha_plant",
    14: "koopa_para_jump_green",
    15: "koopa_para_fly_red",
    16: "koopa_para_fly_green",
    17: "lakitu",
    18: "spiny",
    20: "cheep_fly",
    21: "bowser_flame",
    22: "fireworks",
    23: "bullet_cheep_swarm",
    24: "swarm_stop",
    27: "firebar_clock_slow",
    28: "firebar_clock_fast",
    29: "firebar_counter_slow",
    30: "firebar_counter_fast",
    31: "firebar_long",
    36: "plat_bal",
    37: "plat_std_v",
    38: "plat_l_up",
    39: "plat_l_down",
    40: "plat_std_h",
    41: "plat_drop",
    42: "plat_std_h_b",
    43: "plat_s_up",
    44: "plat_s_down",
    45: "bowser",
    46: "power_up",
    47: "vine",
    48: "flag_enemy",
    49: "flag_victory",
    50: "spring",
    51: "bullet",
    52: "warp",
    53: "toad",
    55: "goomba_duo_lo",
    56: "goomba_trio_lo",
    57: "goomba_duo_hi",
    58: "goomba_trio_hi",
    59: "koopa_duo_lo",
    60: "koopa_trio_lo",
    61: "koopa_duo_hi",
    62: "koopa_trio_hi",
}

from .extract_levels import ALL_LEVELS, RENAME_MAP, EXTRA_LEVELS, \
    SKIP_STAGES, BONUS_AREAS, MISC_AREAS


def _make_mmu(prg_rom):
    return _NESMirroredMMU([
        (0x0, 0x800, False, []),
        (0x8000, 0x10000, True, list(prg_rom))
    ])


def _init_area(stage, prg_rom, sf):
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
    return mmu


def extract_actor_data(stage, prg_rom, sf):
    """Extract all actor/enemy entries for a given level stage."""
    mmu = _init_area(stage, prg_rom, sf)

    area_type = mmu.read(sf['AREATYPE'])
    page_offset = mmu.read(COURSE_PAGE_OFFSET)

    base_idx = mmu.read(COURSE_ACTOR_PAGES + area_type)
    ptr_idx = base_idx + page_offset
    data_lo = mmu.read(COURSE_ACTOR_ADDR_LO + ptr_idx)
    data_hi = mmu.read(COURSE_ACTOR_ADDR_HI + ptr_idx)
    data_addr = (data_hi << 8) | data_lo

    entities = []
    current_page = 0
    offset = 0

    while offset < 512:
        lo = mmu.read(data_addr + offset)
        if lo == 0xFF:
            break

        hi = mmu.read(data_addr + offset + 1)
        offset += 2

        y_type = lo & 0x0F
        x_pos = (lo >> 4) & 0x0F

        if y_type == 0x0E:
            offset += 1
            continue

        new_page = (hi >> 7) & 1
        hard_only = (hi >> 6) & 1
        id_val = hi & 0x3F

        if y_type == 0x0F:
            current_page = id_val
            continue

        if new_page:
            current_page += 1

        actor_id = id_val
        name = ACTOR_NAMES.get(actor_id, f"unknown_{actor_id}")
        col = current_page * 16 + x_pos

        entities.append({
            "type": name,
            "id": actor_id,
            "page": current_page,
            "col": col,
            "row": y_type,
            "x_in_page": x_pos,
            "hard_only": bool(hard_only),
        })

    return entities


def _summarize(entities):
    counts: dict[str, int] = {}
    for e in entities:
        counts[e["type"]] = counts.get(e["type"], 0) + 1
    return ", ".join(f"{v}x{k}" for k, v in sorted(counts.items()))


def extract_all(prg_rom, sf, levels_dir):
    """Extract entities for all levels, bonus areas, and misc areas."""
    smblvlextract.sym_file = sf

    total_entities = 0

    # --- Main levels ---
    for stage in ALL_LEVELS + EXTRA_LEVELS:
        if stage in SKIP_STAGES:
            continue
        key = RENAME_MAP.get(stage, f"{stage[0]}-{stage[1]}")

        level_json_path = levels_dir / f"{key}.json"
        if not level_json_path.exists():
            continue

        try:
            entities = extract_actor_data(stage, prg_rom, sf)
        except Exception as e:
            print(f"  {key}: ERROR — {e}")
            continue

        with open(level_json_path) as f:
            level_data = json.load(f)

        level_data["entities"] = entities
        total_entities += len(entities)
        print(f"  {key}: {len(entities)} entities — {_summarize(entities)}")

        with open(level_json_path, "w") as f:
            json.dump(level_data, f)

    # --- Bonus areas ---
    for key, info in BONUS_AREAS.items():
        level_json_path = levels_dir / f"{key}.json"
        if not level_json_path.exists():
            continue

        try:
            entities = extract_actor_data(info["stage"], prg_rom, sf)
        except Exception as e:
            print(f"  {key}: ERROR — {e}")
            continue

        with open(level_json_path) as f:
            level_data = json.load(f)

        level_data["entities"] = entities
        total_entities += len(entities)
        if entities:
            print(f"  {key}: {len(entities)} entities — {_summarize(entities)}")

        with open(level_json_path, "w") as f:
            json.dump(level_data, f)

    # --- Misc areas ---
    for key, info in MISC_AREAS.items():
        level_json_path = levels_dir / f"{key}.json"
        if not level_json_path.exists():
            continue

        try:
            entities = extract_actor_data(info["stage"], prg_rom, sf)
        except Exception as e:
            print(f"  {key}: ERROR — {e}")
            continue

        with open(level_json_path) as f:
            level_data = json.load(f)

        level_data["entities"] = entities
        total_entities += len(entities)
        if entities:
            print(f"  {key}: {len(entities)} entities — {_summarize(entities)}")

        with open(level_json_path, "w") as f:
            json.dump(level_data, f)

    # Underground EOL has no entities (hardcoded area)
    eol_path = levels_dir / "misc-underground-end.json"
    if eol_path.exists():
        with open(eol_path) as f:
            eol_data = json.load(f)
        eol_data["entities"] = []
        with open(eol_path, "w") as f:
            json.dump(eol_data, f)

    print(f"\nExtracted {total_entities} entities across all areas.")
