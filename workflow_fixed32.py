import json
import pathlib
import re

ROOT = pathlib.Path("/var/home/okijohnr/Projects/oot-hd-backgrounds")
ORIG = ROOT / "originals_named"
OUT_MANIFEST = ROOT / "fixed32_results.json"

# All 32 remaining fixed-camera 320x240 backgrounds (3 already done: link_home, market_alley_000120, shrine_007AF0)
SCENES = [
    ("scenes/shared/kokiri_shop_scene/kokiri_shop_room_0Background_00B490",
     "Kokiri Shop interior in Kokiri Forest (wooden tree-bark walls, wooden counter, warm lantern lighting)"),
    ("scenes/shared/kokiri_home_scene/kokiri_home_room_0Background_006430",
     "Know-It-All Brothers' House top-down interior in Kokiri Forest (circular hollow tree trunk walls, wooden planks, hearth, stools, pots)"),
    ("scenes/shared/entra_scene/entra_room_0Background_000370",
     "Hyrule Castle Town Market Entrance, daytime (angled medieval stone gateway, red-tile roofs, sunny cobblestone walkway, trees)"),
    ("scenes/shared/shop1_scene/shop1_room_0Background_003FB0",
     "Hyrule Castle Town Guard House / Bazaar / Poe Shop interior (stone brick walls, wooden counter, iron lanterns, tiled stone floor)"),
    ("scenes/shared/market_alley_scene/market_alley_room_0Background_025920",
     "Hyrule Castle Town Back Alley view 2, daytime (narrow medieval cobblestone alley, stucco & timber houses, terracotta roofs, trees, barrels, bright blue sky)"),
    ("scenes/shared/market_alley_scene/market_alley_room_0Background_04B120",
     "Hyrule Castle Town Back Alley view 3, daytime (medieval cobblestone corner alley, half-timbered walls, barrels, pots, blue sky)"),
    ("scenes/shared/entra_n_scene/entra_n_room_0Background_000370",
     "Hyrule Castle Town Market Entrance, nighttime (dark moonlit blue-gray ambiance, medieval stone gateway, terracotta roofs, cobblestone walkway, shadows)"),
    ("scenes/shared/enrui_scene/enrui_room_0Background_000360",
     "Hyrule Castle Town Market Entrance in Adult Link's ruined era (overcast eerie purple-brown lighting, cracked/weathered stone walls, dusty ruins, crumbling walkway)"),
    ("scenes/shared/market_alley_n_scene/market_alley_n_room_0Background_000110",
     "Hyrule Castle Town Back Alley view 1, nighttime (dark moonlit cobblestone alley, medieval half-timbered houses, clothesline, barrels, bottles, dark starry night sky)"),
    ("scenes/shared/market_alley_n_scene/market_alley_n_room_0Background_025910",
     "Hyrule Castle Town Back Alley view 2, nighttime (dark moonlit cobblestone alley, medieval half-timbered buildings, dimly lit windows, barrels, dark night sky)"),
    ("scenes/shared/market_alley_n_scene/market_alley_n_room_0Background_04B110",
     "Hyrule Castle Town Back Alley view 3, nighttime (dark moonlit cobblestone alley corner, medieval timber & stone houses, barrels, pots, dark night sky)"),
    ("scenes/shared/kokiri_home3_scene/kokiri_home3_room_0Background_0020C0",
     "House of Twins top-down interior in Kokiri Forest (hollow tree interior, mossy/grassy center rug, wooden deck, firewood, tree-stump stools)"),
    ("scenes/shared/malon_stable_scene/malon_stable_room_0Background_008A50",
     "Lon Lon Ranch Stable top-down interior (rustic wooden plank floors, hay/straw, timber stalls, wooden fences, warm barn lighting)"),
    ("scenes/shared/kakariko_scene/kakariko_room_0Background_0057C0",
     "Kakariko Village House / Carpenters' House top-down interior (plaster walls, wooden plank floor, small table, bed, shelves, pots)"),
    ("scenes/shared/hut_scene/hut_room_0Background_003DA0",
     "Dampé's Gravekeeper Hut interior in Kakariko Graveyard (dimly lit dark timber shack, wooden table with open diary book, bed, rustic planks)"),
    ("scenes/shared/golon_scene/golon_room_0Background_0009D0",
     "Goron Shop interior in Goron City (carved volcanic cavern rock walls, stone display counter, warm subterranean torchlit glow)"),
    ("scenes/shared/zoora_scene/zoora_room_0Background_0009E0",
     "Zora Shop interior in Zora's Domain (wet mossy cavern rock walls, aqua-tinted stone counter, reflective subterranean water cave ambiance)"),
    ("scenes/shared/drag_scene/drag_room_0Background_006660",
     "Kakariko Potion Shop interior (medieval apothecary, wooden shelves lined with potion bottles, counter, timber beams, stone walls)"),
    ("scenes/shared/alley_shop_scene/alley_shop_room_0Background_001430",
     "Market Potion Shop / Alley Shop interior (cut stone block walls, wooden shop counter, apothecary shelves with bottles, warm indoor lighting)"),
    ("scenes/shared/night_shop_scene/night_shop_room_0Background_003160",
     "Bombchu Shop interior in Back Alley (cozy dim stone-and-timber shop, curved wooden counter, shelves with bottles/items, wooden stools)"),
    ("scenes/shared/impa_scene/impa_room_0Background_0017A0",
     "Impa's House / Kakariko House top-down interior (plaster walls, rustic wooden plank floor, wooden tables, chairs, shelves, warm cozy lighting)"),
    ("scenes/shared/labo_scene/labo_room_0Background_006EF0",
     "Impa's Cow House / Back Room top-down interior (stone floor, wooden platform, table, indoor fencing, rustic walls)"),
    ("scenes/shared/tent_scene/tent_room_0Background_00DEA0",
     "Carpenters' Tent / Treasure Chest Shop / Gerudo-style tent interior (ornate patterned red-and-gold woven rugs, stone floor, pots lined up along the wall)"),
    ("scenes/shared/kokiri_home4_scene/kokiri_home4_room_0Background_0000F0",
     "Mido's House top-down interior in Kokiri Forest (hollow tree trunk walls, red carpet runner, wooden floor rings, props and stools)"),
    ("scenes/shared/kokiri_home5_scene/kokiri_home5_room_0Background_0000E0",
     "Saria's House top-down interior in Kokiri Forest (hollow tree trunk walls, circular white woven lace rug in center, cozy tree-stump furniture, pots)"),
    ("scenes/shared/kakariko3_scene/kakariko3_room_0Background_004D80",
     "Back Alley House (Richard's / Dog Lady's House) top-down interior (white plaster walls, wooden floor, bed, table, cupboards, pots)"),
    ("scenes/shared/shrine_scene/shrine_room_0Background_02D2F0",
     "Temple of Time Exterior courtyard side view, daytime (medieval stone cathedral facade, reflecting pools, stone walls, green trees, bright blue sky)"),
    ("scenes/shared/shrine_n_scene/shrine_n_room_0Background_007B10",
     "Temple of Time Exterior front view, nighttime (medieval stone cathedral facade with Triforce arch, Death Mountain, dark starry indigo sky, moonlit trees and pools)"),
    ("scenes/shared/shrine_n_scene/shrine_n_room_0Background_02D310",
     "Temple of Time Exterior courtyard side view, nighttime (moonlit medieval stone cathedral, reflecting pools, dark trees, night sky)"),
    ("scenes/shared/shrine_r_scene/shrine_r_room_0Background_007AF0",
     "Temple of Time Exterior front view in Adult Link's ruined era (weathered stone cathedral with Triforce arch, Death Mountain under ominous dark red-purple stormy sky)"),
    ("scenes/shared/shrine_r_scene/shrine_r_room_0Background_02D2F0",
     "Temple of Time Exterior courtyard side view in Adult Link's ruined era (weathered medieval stone cathedral, overcast gloomy purple-brown twilight, darkened courtyard)"),
    ("scenes/shared/face_shop_scene/face_shop_room_0Background_008E40",
     "Happy Mask Shop interior in Hyrule Castle Town (whimsical giant white mask booth with pink draped curtains, wooden sign with Hylian script, display shelf with masks, warm theatrical lighting)"),
]

def build_prompt(rel_path: str, desc: str) -> str:
    img_path = ORIG / f"{rel_path}.png"
    return (
        f"Edit/restore the input image `{img_path}` (a 320x240 pre-rendered 1998 N64 background from "
        f"The Legend of Zelda: Ocarina of Time: {desc}) into a crisp, high-resolution 4:3 HD restoration.\n\n"
        f"CRITICAL CONSTRAINTS:\n"
        f"- STRICTLY preserve exact pixel geometry, camera angle, vanishing points, wall/floor edges, "
        f"doorways, furniture, props, lighting direction, time-of-day mood, and color palette. A 3D game character "
        f"walks inside this exact camera projection and collision mesh, so NOTHING may move, resize, or be added/removed.\n"
        f"- Completely remove all 1998 JPEG compression blocks, color banding, ringing, and low-res blur.\n"
        f"- Restore sharp, clean, richly textured materials faithful to 1998 N64 pre-rendered CGI / Ocarina of Time's "
        f"warm medieval fantasy aesthetic—NOT smudgy oil paint, melted wax, or glossy modern plastic.\n"
        f"- Output exact 4:3 aspect ratio. Return ONLY the saved image file path."
    )

def extract_path(text: str) -> str:
    m = re.search(r"(/[^\s`'\"<>]+\.(?:jpg|jpeg|png|webp))", text, re.IGNORECASE)
    return m.group(1) if m else text.strip()

async def run_one(item):
    rel_path, desc = item
    short = pathlib.Path(rel_path).name
    prompt = build_prompt(rel_path, desc)
    for attempt in (1, 2):
        try:
            res = await agent(
                prompt,
                schema={"type": "string"},
                role=f"Restore {short}",
                type_name="image-generator",
            )
            out_path = extract_path(res)
            if pathlib.Path(out_path).exists():
                log(f"OK [{short}] -> {out_path}")
                return {"rel_path": rel_path, "status": "ok", "output": out_path}
            log(f"WARN [{short}] attempt {attempt} path not found in response: {res[:120]}")
        except Exception as e:
            log(f"ERR [{short}] attempt {attempt}: {e}")
    return {"rel_path": rel_path, "status": "failed", "output": None}

phase("Restore 32 fixed-camera 2D backgrounds")
results = []
BATCH_SIZE = 8
for i in range(0, len(SCENES), BATCH_SIZE):
    batch = SCENES[i:i + BATCH_SIZE]
    log(f"Starting batch {i // BATCH_SIZE + 1} ({len(batch)} scenes)...")
    batch_res = await parallel(batch, run_one)
    results.extend(batch_res)
    # Persist progress after each batch
    OUT_MANIFEST.write_text(json.dumps(results, indent=2))

ok_count = sum(1 for r in results if r["status"] == "ok")
log(f"Finished fixed-camera batch: {ok_count}/{len(results)} succeeded.")
print(json.dumps({"ok": ok_count, "total": len(results), "failed": [r["rel_path"] for r in results if r["status"] != "ok"]}))
