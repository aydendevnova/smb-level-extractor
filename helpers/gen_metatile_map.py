#!/usr/bin/env python3
"""
Generate metatile ID → name/purpose mapping from smb-master label addresses.
Output: data/metatile_map.txt
"""
import pathlib

METATILE_SIZE = 4

BASES = {
    0: 0x8B10,  # bg_meta_block_0
    1: 0x8BAC,  # bg_meta_block_1
    2: 0x8C64,  # bg_meta_block_2
    3: 0x8C8C,  # bg_meta_block_3
}

def mid(page, addr):
    return ((addr - BASES[page]) // METATILE_SIZE) | (page << 6)

TILES = [
    # Page 0: scenery / background
    (0, 0x8B10, "blank_a", "Empty sky"),
    (0, 0x8B14, "blank_b", "Empty (alt pattern)"),
    (0, 0x8B18, "bush_a", "Bush left"),
    (0, 0x8B1C, "bush_b", "Bush middle"),
    (0, 0x8B20, "bush_c", "Bush right"),
    (0, 0x8B24, "hill_a", "Hill top-left"),
    (0, 0x8B28, "hill_b", "Hill top-right fill"),
    (0, 0x8B2C, "hill_c", "Hill peak"),
    (0, 0x8B30, "hill_d", "Hill right slope"),
    (0, 0x8B34, "hill_e", "Hill left fill"),
    (0, 0x8B38, "hill_f", "Hill body fill"),
    (0, 0x8B3C, "bridge_rope", "Bridge rope"),
    (0, 0x8B40, "chain", "Chain"),
    (0, 0x8B44, "tree_a", "Tree top-left"),
    (0, 0x8B48, "tree_b", "Tree top-mid"),
    (0, 0x8B4C, "tree_c", "Tree top-right"),
    (0, 0x8B50, "pipe_v_a", "Vertical pipe top-left"),
    (0, 0x8B54, "pipe_v_b", "Vertical pipe top-right"),
    (0, 0x8B58, "pipe_v_c", "Vertical pipe body-left"),
    (0, 0x8B5C, "pipe_v_d", "Vertical pipe body-right"),
    (0, 0x8B60, "pipe_v_e", "Vertical pipe shaft"),
    (0, 0x8B64, "pipe_v_f", "Vertical pipe junction"),
    (0, 0x8B68, "plat_b_a", "Balance platform left"),
    (0, 0x8B6C, "plat_b_b", "Balance platform middle"),
    (0, 0x8B70, "plat_b_c", "Balance platform right"),
    (0, 0x8B74, "plat_a_a", "Mushroom platform left"),
    (0, 0x8B78, "plat_a_b", "Mushroom platform middle"),
    (0, 0x8B7C, "plat_a_c", "Mushroom platform right"),
    (0, 0x8B80, "pipe_h_a", "Horizontal pipe entry top"),
    (0, 0x8B84, "pipe_h_b", "Horizontal pipe body"),
    (0, 0x8B88, "pipe_h_c", "Horizontal pipe entry bottom"),
    (0, 0x8B8C, "pipe_h_d", "Horizontal pipe end top"),
    (0, 0x8B90, "pipe_h_e", "Horizontal pipe junction"),
    (0, 0x8B94, "pipe_h_f", "Horizontal pipe end bottom"),
    (0, 0x8B98, "coral", "Coral (underwater)"),
    (0, 0x8B9C, "blank_d", "Empty (erased block placeholder)"),
    (0, 0x8BA0, "flag_ball", "Flagpole ball"),
    (0, 0x8BA4, "pole", "Flagpole shaft"),
    (0, 0x8BA8, "climb_blank", "Climbable blank (vine area)"),

    # Page 1: structural / interactive
    (1, 0x8BAC, "pulley_a", "Pulley rope"),
    (1, 0x8BB0, "pulley_b", "Pulley rope alt"),
    (1, 0x8BB4, "pulley_c", "Pulley wheel left"),
    (1, 0x8BB8, "pulley_d", "Pulley wheel right"),
    (1, 0x8BBC, "pulley_e", "Pulley blank"),
    (1, 0x8BC0, "castle_a", "Castle crenellation left"),
    (1, 0x8BC4, "castle_b", "Castle wall window top"),
    (1, 0x8BC8, "castle_c", "Castle wall solid"),
    (1, 0x8BCC, "castle_d", "Castle wall window bottom"),
    (1, 0x8BD0, "castle_e", "Castle crenellation right"),
    (1, 0x8BD4, "castle_f", "Castle door"),
    (1, 0x8BD8, "castle_g", "Castle dark window"),
    (1, 0x8BDC, "plat_b", "Platform underside fill"),
    (1, 0x8BE0, "post", "Fence post"),
    (1, 0x8BE4, "tree_trunk", "Tree trunk"),
    (1, 0x8BE8, "tree_a", "Tree edge left"),
    (1, 0x8BEC, "tree_b", "Tree canopy fill"),
    (1, 0x8BF0, "brick_a", "Brick — PLAIN (overworld pattern, breakable)"),
    (1, 0x8BF4, "brick_b", "Brick — PLAIN (solid pattern, underground/castle)"),
    (1, 0x8BF8, "brick_c", "Brick — PLAIN (unnamed, same as brick_a)"),
    (1, 0x8BFC, "floor_normal", "Ground surface (overworld)"),
    (1, 0x8C00, "brick_d", "Brick — contains VINE"),
    (1, 0x8C04, "brick_e", "Brick — contains STAR"),
    (1, 0x8C08, "brick_f", "Brick — contains MULTI-COIN"),
    (1, 0x8C0C, "brick_g", "Brick — contains 1-UP MUSHROOM"),
    (1, 0x8C10, "brick_h", "Brick — contains VINE (alt)"),
    (1, 0x8C14, "brick_i", "Brick — contains STAR (alt)"),
    (1, 0x8C18, "brick_j", "Brick — contains MULTI-COIN (alt)"),
    (1, 0x8C1C, "brick_k", "Brick — contains 1-UP MUSHROOM (alt)"),
    (1, 0x8C20, "brick_l", "Brick — reserved/unused"),
    (1, 0x8C24, "brick_m", "Brick — reserved/unused"),
    (1, 0x8C28, "blank_b", "Hidden COIN block (invisible until hit)"),
    (1, 0x8C2C, "blank_c", "Hidden 1-UP block (invisible until hit)"),
    (1, 0x8C30, "stair", "Stair block"),
    (1, 0x8C34, "floor_castle", "Castle floor"),
    (1, 0x8C38, "bridge_base", "Bridge column"),
    (1, 0x8C3C, "cannon_a", "Bullet Bill cannon top"),
    (1, 0x8C40, "cannon_b", "Bullet Bill cannon middle"),
    (1, 0x8C44, "cannon_c", "Bullet Bill cannon base"),
    (1, 0x8C48, "spring_bg_a", "Springboard background top"),
    (1, 0x8C4C, "spring_bg_b", "Springboard background bottom"),
    (1, 0x8C50, "floor_underwater", "Underwater floor"),
    (1, 0x8C54, "spring_bg_c", "Springboard background (variant)"),
    (1, 0x8C58, "pipe_water_a", "Underwater pipe top"),
    (1, 0x8C5C, "pipe_water_b", "Underwater pipe bottom"),
    (1, 0x8C60, "flag_ball_1", "Flagpole ball (page 1)"),

    # Page 2: atmospheric / clouds / water
    (2, 0x8C64, "cloud_a", "Cloud left"),
    (2, 0x8C68, "cloud_b", "Cloud middle"),
    (2, 0x8C6C, "cloud_c", "Cloud right"),
    (2, 0x8C70, "cloud_d", "Cloud bottom-left"),
    (2, 0x8C74, "cloud_e", "Cloud bottom-middle"),
    (2, 0x8C78, "cloud_f", "Cloud bottom-right"),
    (2, 0x8C7C, "water_a", "Water surface"),
    (2, 0x8C80, "water_b", "Water body"),
    (2, 0x8C84, "cloud_small", "Small cloud"),
    (2, 0x8C88, "bridge_castle", "Castle drawbridge"),

    # Page 3: special objects
    (3, 0x8C8C, "block_q_a", "? Block — contains COIN"),
    (3, 0x8C90, "block_q_b", "? Block — contains POWERUP (mushroom/fire flower)"),
    (3, 0x8C94, "coin_a", "Coin (collectible, animation frame 1)"),
    (3, 0x8C98, "coin_b", "Coin (collectible, animation frame 2)"),
    (3, 0x8C9C, "block_invis", "Used/empty block (after being hit)"),
    (3, 0x8CA0, "axe", "Bowser's axe"),
]

PAGE_NAMES = {
    0: "Page 0 — Scenery / Background (palette 0)",
    1: "Page 1 — Structural / Interactive (palette 1)",
    2: "Page 2 — Atmospheric (palette 2)",
    3: "Page 3 — Special Objects (palette 3)",
}


if __name__ == "__main__":
    script_dir = pathlib.Path(__file__).parent
    out_path = script_dir.parent / "data" / "metatile_map.txt"

    entries_by_page = {p: [] for p in range(4)}
    for page, addr, name, desc in TILES:
        tile_id = mid(page, addr)
        entries_by_page[page].append((tile_id, name, desc))

    lines = [
        "SUPER MARIO BROS — METATILE ID REFERENCE",
        "=" * 55,
        "",
        "Metatile ID = (page << 6) | index",
        "  Page (bits 7-6): selects palette group (0-3)",
        "  Index (bits 5-0): selects tile within the group",
        "",
    ]

    for page in range(4):
        entries = sorted(entries_by_page[page], key=lambda e: e[0])
        lines.append(PAGE_NAMES[page])
        lines.append("-" * 55)
        for tile_id, name, desc in entries:
            lines.append(f"  {tile_id:>3d}  {name:<20s} {desc}")
        lines.append("")

    lines.append("")
    lines.append("INTERACTIVE BLOCK CONTENTS")
    lines.append("=" * 55)
    lines.append("Visually identical bricks/blocks that contain different items.")
    lines.append("Contents determined at level-design time by the area parser.")
    lines.append("")
    lines.append("  ? Blocks:")
    lines.append("    192  block_q_a  → Coin")
    lines.append("    193  block_q_b  → Powerup (mushroom if small, fire flower if big)")
    lines.append("")
    lines.append("  Bricks with items:")
    lines.append("     85  brick_d    → Vine")
    lines.append("     86  brick_e    → Star")
    lines.append("     87  brick_f    → Multi-coin (repeated coins until timer expires)")
    lines.append("     88  brick_g    → 1-UP mushroom")
    lines.append("     89  brick_h    → Vine (alt)")
    lines.append("     90  brick_i    → Star (alt)")
    lines.append("     91  brick_j    → Multi-coin (alt)")
    lines.append("     92  brick_k    → 1-UP mushroom (alt)")
    lines.append("")
    lines.append("  Hidden blocks (invisible until hit from below):")
    lines.append("     95  blank_b    → Coin")
    lines.append("     96  blank_c    → 1-UP mushroom")
    lines.append("")
    lines.append("  Plain bricks (no item, breakable by big Mario):")
    lines.append("     81  brick_a    → Empty (overworld brick pattern)")
    lines.append("     82  brick_b    → Empty (solid brick pattern)")
    lines.append("     83  brick_c    → Empty (same graphics as brick_a)")
    lines.append("")

    with open(out_path, "w") as f:
        f.write("\n".join(lines))
    print(f"Written to {out_path}")
