# SMB Level Extractor

A tool to extract ALL the levels from Super Mario Bros. into a JSON of metatiles with entities, and PNGs.

```
pip install -r requirements.txt
python3 main.py
```

Place `smb.nes` (US NTSC) in the project root before running.

Extracts all 34 Super Mario Bros levels (worlds 1-1 through 8-4, plus glitch levels 8-5 and 8-6) into structured JSON files and rendered PNG images. JSON includes metatile grids and enemy/entity placement data. Images render tiles only — no sprites.

## Output

```
output/
├── levels/          # JSON per level
│   ├── 1-1.json
│   └── ...
└── images/          # PNG per area
    ├── 1-1.png
    ├── 1-1_bonus_room.png
    └── ...
```

### JSON structure

Each level file contains an `areas` array. The first entry is always the main playable area; additional entries are sub-areas (bonus rooms, underground sections, water sections).

```json
{
  "areas": [
    {
      "name": "Main",
      "area_type": 1,
      "area_type_name": "overworld",
      "rows": 13,
      "cols": 223,
      "grid": [[0, 0, ...], ...],
      "entities": [
        {"type": "goomba", "id": 6, "page": 0, "col": 6, "row": 11, "hard_only": false}
      ]
    }
  ]
}
```

- `grid` — 2D array of metatile IDs (13 rows x N columns). Each metatile is a 16x16 pixel tile.
- `entities` — enemy and object placements. `hard_only` marks enemies that only appear on hard mode (worlds 5-8 re-use worlds 1-4 layouts with extra enemies).
- `area_type` — 0: water, 1: overworld, 2: underground, 3: castle.

### Images

One PNG per area, rendered at native NES resolution (16px per metatile). Sub-areas are separate files suffixed with the area name (e.g. `4-2_underground.png`). Levels with pipe exits (1-2, 2-2, 4-2, 7-2) include the flag section appended to the main area in both JSON and image.

## How it works

The extractor uses 6502 CPU emulation (via `py65emu`) to run the actual SMB area parser routines from the PRG-ROM. Rather than reverse-engineering the compressed level format directly, it initializes the NES CPU state, calls the ROM's `LOADAREAPOINTER`, `INITIALIZEAREA`, and `AREAPARSERCORE` subroutines, then reads the resulting metatile buffer from RAM — the same buffer the real NES PPU would read from.

### Pipeline

1. **ROM extraction** — Parses the iNES header from `smb.nes`, splits out PRG-ROM (32KB) and CHR-ROM (8KB), writes an NTSC palette and symbol file to `extraction/output/`.

2. **Level extraction** — For each of the 34 levels, sets `WORLDNUMBER` and `AREANUMBER` in emulated RAM, runs the area parser column-by-column, and captures the 13-row metatile buffer after each column. Stops when the output starts repeating (the ROM loops the level data). Handles sub-areas (bonus rooms, underground pipes, water sections) and appends the hardcoded flag section to pipe-exit levels.

3. **Entity extraction** — Reads the actor data tables from PRG-ROM (`COURSE_ACTOR_PAGES`, `COURSE_ACTOR_ADDR_LO/HI`). Each actor record is 2 bytes encoding position, type, and hard-mode flag. Merges entity data into the existing level JSONs.

4. **Image rendering** — For each area, the metatile IDs are resolved to their 2x2 CHR tile definitions via the `METATILEGRAPHICS` tables, colored using the area's palette, and composited into a full level image.

### Metatile system

Each metatile ID encodes two things: a palette group (bits 7-6) and an index (bits 5-0). The palette group selects one of four 4-color NES palettes; the index selects a 2x2 block of 8x8 CHR tiles. This gives 4 pages of up to 64 metatiles each. Reference data in `data/metatile_map.txt` maps every ID to a name and description. `data/metatile_tileset_map.json` maps IDs to scene types and interactive properties (e.g. brick contents).

## Project structure

```
main.py                        # Entry point
requirements.txt
extraction/
├── extract_rom.py             # iNES ROM parser
├── smblvlextract.py           # 6502 CPU emulation + level loader
├── extract_levels.py          # Batch level grid extraction
├── extract_entities.py        # Batch entity extraction
└── output/                    # Extracted ROM data (auto-generated)
data/
├── metatile_map.txt           # Metatile ID reference
└── metatile_tileset_map.json  # Metatile scene/prop mapping
helpers/
├── gen_metatile_map.py        # Generates metatile_map.txt
└── metatile_reference.py      # Generates metatile reference sheet
```

## Credits

Level extraction core (`smblvlextract.py`) by [Matthew Earl](http://matthewearl.github.io/2018/06/28/smb-level-extractor/).

Symbol addresses derived from [Super Mario Bros. Meta-Disassembly](https://gitlab.com/segaloco/smb).
