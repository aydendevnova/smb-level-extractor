#!/usr/bin/env python3
"""
Generate level_builder.gd for the Godot project.

Outputs a @tool script that parses a single flat-format level JSON and builds
TileMapLayers + scene instances in the Godot editor.

Usage:
    python3 helpers/generate_level_builder.py <output_path>

    e.g. python3 helpers/generate_level_builder.py \
         ../super-mario-bros-in-godot/scripts/level_builder.gd
"""

import sys
import pathlib

# Metatile ID → placement info
# Format: either [atlas_col, atlas_row, "layer_key"]
#         or "res://scenes/..." (single scene)
#         or ["res://scenes/...", {prop: val}] (scene with properties)
METATILE_MAP = {
    2:  [0, 13, "scenery"],
    3:  [1, 13, "scenery"],
    4:  [2, 13, "scenery"],
    5:  [6, 11, "scenery"],
    6:  [7, 11, "scenery"],
    7:  [7, 10, "scenery"],
    8:  [8, 11, "scenery"],
    9:  [3, 11, "scenery"],
    10: [2, 11, "scenery"],
    11: [2, 7, "scenery"],
    12: "res://scenes/sprites/chain.tscn",
    13: [1, 6, "scenery"],
    14: [0, 7, "scenery"],
    15: [1, 7, "scenery"],
    16: [7, 5, "scenery"],
    17: [8, 5, "scenery"],
    18: [7, 5, "scenery"],
    19: [8, 5, "scenery"],
    20: [7, 6, "scenery"],
    21: [8, 6, "scenery"],
    22: [0, 5, "scenery"],
    23: [2, 5, "scenery"],
    24: [3, 5, "scenery"],
    25: [4, 5, "scenery"],
    26: [5, 5, "scenery"],
    27: [6, 5, "scenery"],
    28: [5, 7, "scenery"],
    29: [6, 7, "scenery"],
    30: [7, 7, "scenery"],
    31: [5, 8, "scenery"],
    32: [6, 8, "scenery"],
    33: [7, 8, "scenery"],
    34: [4, 7, "scenery"],
    36: [3, 8, "scenery"],
    37: [2, 8, "scenery"],
    64: [3, 3, "background"],
    65: [2, 2, "background"],
    66: [1, 2, "background"],
    67: [3, 2, "background"],
    69: [4, 0, "background"],
    70: [3, 1, "background"],
    71: [2, 0, "background"],
    72: [5, 1, "background"],
    73: [5, 0, "background"],
    74: [6, 0, "background"],
    75: [6, 1, "background"],
    76: [1, 1, "background"],
    77: [2, 3, "background"],
    78: [1, 3, "background"],
    79: [4, 2, "background"],
    80: [4, 3, "background"],
    81: ["res://scenes/sprites/brick_bg_highlight.tscn", {"contents": "empty"}],
    82: ["res://scenes/sprites/brick_bg.tscn", {"contents": "empty"}],
    83: ["res://scenes/sprites/brick_bg.tscn", {"contents": "empty"}],
    84: [0, 0, "background"],
    85: ["res://scenes/sprites/brick_bg_highlight.tscn", {"contents": "powerup"}],
    86: ["res://scenes/sprites/brick_bg_highlight.tscn", {"contents": "vine"}],
    87: ["res://scenes/sprites/brick_bg_highlight.tscn", {"contents": "star"}],
    88: ["res://scenes/sprites/brick_bg_highlight.tscn", {"contents": "multi_coin"}],
    89: ["res://scenes/sprites/brick_bg_highlight.tscn", {"contents": "one_up"}],
    90: ["res://scenes/sprites/brick_bg.tscn", {"contents": "powerup"}],
    91: ["res://scenes/sprites/brick_bg.tscn", {"contents": "vine"}],
    92: ["res://scenes/sprites/brick_bg.tscn", {"contents": "star"}],
    93: ["res://scenes/sprites/brick_bg.tscn", {"contents": "multi_coin"}],
    94: ["res://scenes/sprites/brick_bg.tscn", {"contents": "one_up"}],
    95: ["res://scenes/sprites/brick_bg.tscn", {"contents": "invisible_coin"}],
    96: ["res://scenes/sprites/brick_bg.tscn", {"contents": "invisible_one_up"}],
    97: [0, 1, "background"],
    98: [0, 3, "background"],
    100: "res://scenes/sprites/cannon_top.tscn",
    101: "res://scenes/sprites/cannon_mid.tscn",
    102: "res://scenes/sprites/cannon_base.tscn",
    105: [0, 2, "background"],
    128: [12, 0, "atmospheric"],
    129: [13, 0, "atmospheric"],
    130: [14, 0, "atmospheric"],
    131: [12, 1, "atmospheric"],
    132: [13, 1, "atmospheric"],
    133: [14, 1, "atmospheric"],
    134: [13, 3, "atmospheric"],
    135: [14, 3, "atmospheric"],
    136: "res://scenes/sprites/cloud_small.tscn",
    137: [15, 3, "atmospheric"],
    192: ["res://scenes/sprites/question_block.tscn", {"contents": "coin"}],
    193: ["res://scenes/sprites/question_block.tscn", {"contents": "powerup"}],
    194: "res://scenes/sprites/coin_a.tscn",
    195: "res://scenes/sprites/coin_b.tscn",
    196: ["res://scenes/sprites/block_empty_bg.tscn", {"contents": "fireball"}],
    197: "res://scenes/sprites/axe.tscn",
}

ENTITY_SCENE_MAP = {
    "goomba":                ["res://scenes/enemies/goomba.tscn", 16],
    "koopa_green":           ["res://scenes/enemies/koopa_troopa.tscn", 24],
    "koopa_red":             ["res://scenes/enemies/koopa_troopa.tscn", 24],
    "koopa_para_jump_green": ["res://scenes/enemies/paratroopa.tscn", 24],
    "koopa_para_fly_green":  ["res://scenes/enemies/paratroopa.tscn", 24],
    "koopa_para_fly_red":    ["res://scenes/enemies/paratroopa.tscn", 24],
    "koopa_para_jump_red":   ["res://scenes/enemies/paratroopa.tscn", 24],
    "buzzy_beetle":          ["res://scenes/enemies/buzzy_beetle.tscn", 16],
    "blooper":               ["res://scenes/enemies/blooper.tscn", 24],
    "cheep_red":             ["res://scenes/enemies/cheep_cheep.tscn", 16],
    "cheep_grey":            ["res://scenes/enemies/cheep_cheep.tscn", 16],
    "cheep_fly":             ["res://scenes/enemies/cheep_cheep.tscn", 16],
    "hammer_bro":            ["res://scenes/enemies/hammer_bro.tscn", 24],
    "lakitu":                ["res://scenes/enemies/lakitu.tscn", 24],
    "piranha_plant":         ["res://scenes/enemies/piranha_plant.tscn", 24],
    "spiny":                 ["res://scenes/enemies/spiny.tscn", 16],
    "podoboo":               ["res://scenes/enemies/podoboo.tscn", 16],
    "bowser":                ["res://scenes/enemies/bowser.tscn", 32],
    "bullet":                ["res://scenes/enemies/bullet_bill.tscn", 16],
    "spring":                ["res://scenes/enemies/springboard.tscn", 24],
    "toad":                  ["res://scenes/enemies/toad.tscn", 24],
    "princess":              ["res://scenes/enemies/princess.tscn", 24],
    "plat_std_h":            ["res://scenes/sprites/platform_moving_longer.tscn", 16, {"movement_type": 0}],
    "plat_std_h_b":          ["res://scenes/sprites/platform_moving_longer.tscn", 16, {"movement_type": 6}],
    "plat_std_v":            ["res://scenes/sprites/platform_moving_longer.tscn", 16, {"movement_type": 1}],
    "plat_l_up":             ["res://scenes/sprites/platform_moving_longer.tscn", 16, {"movement_type": 2}],
    "plat_s_up":             ["res://scenes/sprites/platform_moving_longer.tscn", 16, {"movement_type": 2}],
    "plat_l_down":           ["res://scenes/sprites/platform_moving_longer.tscn", 16, {"movement_type": 3}],
    "plat_s_down":           ["res://scenes/sprites/platform_moving_longer.tscn", 16, {"movement_type": 3}],
    "plat_drop":             ["res://scenes/sprites/platform_moving_longer.tscn", 16, {"movement_type": 4}],
    "plat_bal":              ["res://scenes/sprites/platform_moving_longer.tscn", 16, {"movement_type": 5}],
}

GROUP_SPAWNER_MAP = {
    "goomba_duo_lo":  ["res://scenes/enemies/goomba.tscn", 2, 16],
    "goomba_trio_lo": ["res://scenes/enemies/goomba.tscn", 3, 16],
    "goomba_duo_hi":  ["res://scenes/enemies/goomba.tscn", 2, 16],
    "goomba_trio_hi": ["res://scenes/enemies/goomba.tscn", 3, 16],
    "koopa_duo_lo":   ["res://scenes/enemies/koopa_troopa.tscn", 2, 24],
    "koopa_trio_lo":  ["res://scenes/enemies/koopa_troopa.tscn", 3, 24],
    "koopa_duo_hi":   ["res://scenes/enemies/koopa_troopa.tscn", 2, 24],
    "koopa_trio_hi":  ["res://scenes/enemies/koopa_troopa.tscn", 3, 24],
}

LAYER_DEFS = [
    ("background",  "Background",  "res://tilesets/background_tileset.tres",  1),
    ("scenery",     "Scenery",     "res://tilesets/scenery_tileset.tres",     3),
    ("atmospheric", "Atmospheric", "res://tilesets/atmospheric_tileset.tres", 6),
    ("red_enemies", "RedEnemies",  "res://tilesets/red_enemies.tres",        7),
]


def _format_metatile_entry(entry):
    """Convert a Python metatile entry to GDScript literal."""
    if isinstance(entry, str):
        return f'&"{entry}"'
    if isinstance(entry, list) and len(entry) == 3 and isinstance(entry[2], str):
        return f'[{entry[0]}, {entry[1]}, &"{entry[2]}"]'
    if isinstance(entry, list) and len(entry) == 2 and isinstance(entry[0], str):
        props = ", ".join(f'&"{k}": "{v}"' for k, v in entry[1].items())
        return f'[&"{entry[0]}", {{{props}}}]'
    return repr(entry)


def _format_entity_entry(entry):
    """Convert a Python entity entry to GDScript literal."""
    if len(entry) == 2:
        return f'["{entry[0]}", {entry[1]}]'
    if len(entry) == 3:
        props = ", ".join(f'&"{k}": {v}' for k, v in entry[2].items())
        return f'["{entry[0]}", {entry[1]}, {{{props}}}]'
    return repr(entry)


def _format_group_entry(entry):
    return f'["{entry[0]}", {entry[1]}, {entry[2]}]'


def generate():
    lines = []
    w = lines.append

    w('@tool')
    w('extends Node2D')
    w('## Parses a level JSON file and builds it as TileMapLayers + scene instances.')
    w('## Generated by helpers/generate_level_builder.py')
    w('')
    w('##--------------------')
    w('## DO NOT EDIT BY HAND')
    w('##--------------------')
    w('')
    w('@export_file("*.json") var level_json_path: String = ""')
    w('')
    w('@export var build_level: bool = false:')
    w('\tset(value):')
    w('\t\tif value and Engine.is_editor_hint():')
    w('\t\t\t_build_level()')
    w('')
    w('@export var clear_level: bool = false:')
    w('\tset(value):')
    w('\t\tif value and Engine.is_editor_hint():')
    w('\t\t\t_clear_level()')
    w('')
    w('@export var update_palette: bool = false:')
    w('\tset(value):')
    w('\t\tif value and Engine.is_editor_hint():')
    w('\t\t\t_update_palette()')
    w('')
    w('@export var world_theme: Palette.WorldTheme = Palette.WorldTheme.OVERWORLD')
    w('@export var scenery_type: Palette.SceneryType = Palette.SceneryType.DEFAULT')
    w('@export var force_black_bg: bool = false')
    w('')
    w('const METATILE_PX := 16')
    w('')
    w('const THEME_FROM_AREA_TYPE := {')
    w('\t"overworld": Palette.WorldTheme.OVERWORLD,')
    w('\t"underground": Palette.WorldTheme.UNDERGROUND,')
    w('\t"castle": Palette.WorldTheme.CASTLE,')
    w('\t"water": Palette.WorldTheme.UNDERWATER,')
    w('}')
    w('')

    # LAYER_DEFS
    w('const LAYER_DEFS: Array[Array] = [')
    for key, display, path, sprite_type in LAYER_DEFS:
        w(f'\t[&"{key}", "{display}", "{path}", {sprite_type}],')
    w(']')
    w('')

    # METATILE_MAP
    w('const METATILE_MAP := {')
    for mid in sorted(METATILE_MAP.keys()):
        entry = METATILE_MAP[mid]
        w(f'\t{mid}: {_format_metatile_entry(entry)},')
    w('}')
    w('')

    # ENTITY_SCENE_MAP
    w('const ENTITY_SCENE_MAP := {')
    for etype, entry in ENTITY_SCENE_MAP.items():
        w(f'\t"{etype}": {_format_entity_entry(entry)},')
    w('}')
    w('')

    # GROUP_SPAWNER_MAP
    w('const GROUP_SPAWNER_MAP := {')
    for etype, entry in GROUP_SPAWNER_MAP.items():
        w(f'\t"{etype}": {_format_group_entry(entry)},')
    w('}')
    w('')
    w('')

    # _update_palette
    w('func _update_palette() -> void:')
    w('\tvar shader := load("res://scripts/palette_swap.gdshader") as Shader')
    w('\tfor child in get_children():')
    w('\t\tif child is TileMapLayer:')
    w('\t\t\tvar sprite_type: int = child.get(&"sprite_type")')
    w('\t\t\tvar pal_id: int = Palette.PALETTE_TABLE[sprite_type][world_theme]')
    w('\t\t\tif sprite_type == 3 and Palette.SCENERY_OVERRIDE.has(scenery_type):')
    w('\t\t\t\tpal_id = Palette.SCENERY_OVERRIDE[scenery_type]')
    w('\t\t\tvar mat := child.material as ShaderMaterial')
    w('\t\t\tif mat == null:')
    w('\t\t\t\tmat = ShaderMaterial.new()')
    w('\t\t\t\tmat.shader = shader')
    w('\t\t\t\tchild.material = mat')
    w('\t\t\tmat.set_shader_parameter("palette_id", pal_id)')
    w('\tprint("[LevelBuilder] Palettes updated")')
    w('')
    w('')

    # _clear_level
    w('func _clear_level() -> void:')
    w('\tfor i in range(get_child_count() - 1, -1, -1):')
    w('\t\tvar child := get_child(i)')
    w('\t\tremove_child(child)')
    w('\t\tchild.free()')
    w('\tprint("[LevelBuilder] Cleared all children")')
    w('')
    w('')

    # _build_tiles
    w('func _build_tiles(grid: Array, rows: int, cols: int) -> Dictionary:')
    w('\tvar root := get_tree().edited_scene_root')
    w('\tvar shader := load("res://scripts/palette_swap.gdshader") as Shader')
    w('\tvar pal_script := load("res://scripts/palette_swap.gd") as Script')
    w('')
    w('\tvar layers: Dictionary = {}')
    w('\tfor def in LAYER_DEFS:')
    w('\t\tvar key: StringName = def[0]')
    w('\t\tvar display: String = def[1]')
    w('\t\tvar tileset_path: String = def[2]')
    w('\t\tvar sprite_type: int = def[3]')
    w('\t\tvar pal_id: int = Palette.PALETTE_TABLE[sprite_type][world_theme]')
    w('\t\tif sprite_type == 3 and Palette.SCENERY_OVERRIDE.has(scenery_type):')
    w('\t\t\tpal_id = Palette.SCENERY_OVERRIDE[scenery_type]')
    w('')
    w('\t\tvar layer := TileMapLayer.new()')
    w('\t\tlayer.name = display')
    w('\t\tlayer.tile_set = load(tileset_path)')
    w('')
    w('\t\tvar mat := ShaderMaterial.new()')
    w('\t\tmat.shader = shader')
    w('\t\tmat.set_shader_parameter("palette_id", pal_id)')
    w('\t\tlayer.material = mat')
    w('')
    w('\t\tlayer.set_script(pal_script)')
    w('\t\tlayer.set(&"sprite_type", sprite_type)')
    w('')
    w('\t\tadd_child(layer)')
    w('\t\tlayer.owner = root')
    w('\t\tlayers[key] = layer')
    w('')
    w('\tvar scenes_node := Node2D.new()')
    w('\tscenes_node.name = "Scenes"')
    w('\tadd_child(scenes_node)')
    w('\tscenes_node.owner = root')
    w('')
    w('\tvar placed_tiles := 0')
    w('\tvar placed_scenes := 0')
    w('\tvar unknown: Dictionary = {}')
    w('')
    w('\tfor row_idx in range(rows):')
    w('\t\tvar row_data: Array = grid[row_idx]')
    w('\t\tfor col_idx in range(cols):')
    w('\t\t\tvar mid: int = int(row_data[col_idx])')
    w('\t\t\tif mid == 0:')
    w('\t\t\t\tcontinue')
    w('\t\t\tif not METATILE_MAP.has(mid):')
    w('\t\t\t\tunknown[mid] = unknown.get(mid, 0) + 1')
    w('\t\t\t\tcontinue')
    w('')
    w('\t\t\tvar entry = METATILE_MAP[mid]')
    w('\t\t\tif entry is StringName or entry is String:')
    w('\t\t\t\tvar scene := load(str(entry)) as PackedScene')
    w('\t\t\t\tif scene:')
    w('\t\t\t\t\tvar inst := scene.instantiate()')
    w('\t\t\t\t\tinst.position = Vector2(col_idx * METATILE_PX, row_idx * METATILE_PX)')
    w('\t\t\t\t\tscenes_node.add_child(inst)')
    w('\t\t\t\t\tinst.owner = root')
    w('\t\t\t\t\tplaced_scenes += 1')
    w('\t\t\telif entry is Array and entry.size() == 2 and (entry[0] is StringName or entry[0] is String):')
    w('\t\t\t\tvar scene := load(str(entry[0])) as PackedScene')
    w('\t\t\t\tif scene:')
    w('\t\t\t\t\tvar inst := scene.instantiate()')
    w('\t\t\t\t\tinst.position = Vector2(col_idx * METATILE_PX, row_idx * METATILE_PX)')
    w('\t\t\t\t\tvar props: Dictionary = entry[1]')
    w('\t\t\t\t\tfor prop_name in props:')
    w('\t\t\t\t\t\tinst.set(prop_name, props[prop_name])')
    w('\t\t\t\t\tscenes_node.add_child(inst)')
    w('\t\t\t\t\tinst.owner = root')
    w('\t\t\t\t\tplaced_scenes += 1')
    w('\t\t\telif entry is Array:')
    w('\t\t\t\tvar layer: TileMapLayer = layers[entry[2]]')
    w('\t\t\t\tlayer.set_cell(Vector2i(col_idx, row_idx), 0, Vector2i(entry[0], entry[1]))')
    w('\t\t\t\tplaced_tiles += 1')
    w('')
    w('\treturn {"tiles": placed_tiles, "scenes": placed_scenes, "unknown": unknown}')
    w('')
    w('')

    # _build_entities
    w('func _build_entities(entities: Array) -> int:')
    w('\tvar root := get_tree().edited_scene_root')
    w('\tvar entities_node := Node2D.new()')
    w('\tentities_node.name = "Entities"')
    w('\tadd_child(entities_node)')
    w('\tentities_node.owner = root')
    w('')
    w('\tvar placed := 0')
    w('\tfor entity in entities:')
    w('\t\tvar etype: String = entity["type"]')
    w('\t\tvar col: int = int(entity["col"])')
    w('\t\tvar row: int = int(entity["row"])')
    w('\t\tif ENTITY_SCENE_MAP.has(etype):')
    w('\t\t\tvar entry: Array = ENTITY_SCENE_MAP[etype]')
    w('\t\t\tvar scene := load(entry[0]) as PackedScene')
    w('\t\t\tvar h: int = entry[1]')
    w('\t\t\tif scene:')
    w('\t\t\t\tvar inst := scene.instantiate()')
    w('\t\t\t\tinst.position = Vector2(col * METATILE_PX, row * METATILE_PX - h)')
    w('\t\t\t\tif entry.size() > 2:')
    w('\t\t\t\t\tvar props: Dictionary = entry[2]')
    w('\t\t\t\t\tfor prop_name in props:')
    w('\t\t\t\t\t\tinst.set(prop_name, props[prop_name])')
    w('\t\t\t\tentities_node.add_child(inst)')
    w('\t\t\t\tinst.owner = root')
    w('\t\t\t\tplaced += 1')
    w('\t\telif GROUP_SPAWNER_MAP.has(etype):')
    w('\t\t\tvar group_def: Array = GROUP_SPAWNER_MAP[etype]')
    w('\t\t\tvar scene := load(group_def[0]) as PackedScene')
    w('\t\t\tvar count: int = group_def[1]')
    w('\t\t\tvar h: int = group_def[2]')
    w('\t\t\tif scene:')
    w('\t\t\t\tfor i in range(count):')
    w('\t\t\t\t\tvar inst := scene.instantiate()')
    w('\t\t\t\t\tinst.position = Vector2((col + i) * METATILE_PX, row * METATILE_PX - h)')
    w('\t\t\t\t\tentities_node.add_child(inst)')
    w('\t\t\t\t\tinst.owner = root')
    w('\t\t\t\t\tplaced += 1')
    w('')
    w('\treturn placed')
    w('')
    w('')

    # _build_level
    w('func _build_level() -> void:')
    w('\tif level_json_path.is_empty():')
    w('\t\tpush_error("[LevelBuilder] No level JSON path set")')
    w('\t\treturn')
    w('')
    w('\tvar file := FileAccess.open(level_json_path, FileAccess.READ)')
    w('\tif not file:')
    w('\t\tpush_error("[LevelBuilder] Cannot open: %s" % level_json_path)')
    w('\t\treturn')
    w('')
    w('\tvar data = JSON.parse_string(file.get_as_text())')
    w('\tfile.close()')
    w('\tif data == null:')
    w('\t\tpush_error("[LevelBuilder] Failed to parse JSON")')
    w('\t\treturn')
    w('')
    w('\t_clear_level()')
    w('')
    w('\tvar area_type_name: String = data.get("area_type_name", "overworld")')
    w('\tvar rows: int = int(data["rows"])')
    w('\tvar cols: int = int(data["cols"])')
    w('\tvar grid: Array = data["grid"]')
    w('\tvar entities: Array = data.get("entities", [])')
    w('')
    w('\tworld_theme = THEME_FROM_AREA_TYPE.get(area_type_name, Palette.WorldTheme.OVERWORLD)')
    w('\tnotify_property_list_changed()')
    w('')
    w('\tvar result := _build_tiles(grid, rows, cols)')
    w('')
    w('\tvar entity_count := 0')
    w('\tif entities.size() > 0:')
    w('\t\tentity_count = _build_entities(entities)')
    w('')
    w('\tprint("[LevelBuilder] %s: %d tiles, %d scenes, %d entities (%dx%d)" % [')
    w('\t\t\tarea_type_name, result["tiles"], result["scenes"], entity_count, cols, rows])')
    w('')
    w('\tif result["unknown"].size() > 0:')
    w('\t\tvar sorted_keys := result["unknown"].keys()')
    w('\t\tsorted_keys.sort()')
    w('\t\tfor k in sorted_keys:')
    w('\t\t\tprint("[LevelBuilder]   unknown metatile %d  ×%d" % [k, result["unknown"][k]])')
    w('')

    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <output_path>")
        print(f"  e.g. {sys.argv[0]} ../super-mario-bros-in-godot/scripts/level_builder.gd")
        sys.exit(1)

    out_path = pathlib.Path(sys.argv[1])
    content = generate()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content)
    print(f"Generated {out_path} ({len(content)} bytes)")
