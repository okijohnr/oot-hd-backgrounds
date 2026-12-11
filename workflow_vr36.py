import json
import pathlib
import re

ROOT = pathlib.Path("/var/home/okijohnr/Projects/oot-hd-backgrounds")
MANIFEST_IN = ROOT / "vr_pairs_manifest.json"
OUT_MANIFEST = ROOT / "vr36_results.json"

ROOM_DESCS = {
    "vr_ALVR_static": "Hyrule Castle Town Market Potion Shop interior (medieval stone block walls, wooden shop counter, apothecary shelves with potion bottles, warm lighting)",
    "vr_DGVR_static": "Kakariko Village Potion Shop interior (rustic medieval apothecary, timber walls and wooden counter, shelves, lanterns)",
    "vr_FCVR_static": "Happy Mask Shop interior (whimsical white mask shop booth with pink draped curtains, wooden counter, colorful theatrical shop)",
    "vr_GLVR_static": "Goron Shop interior in Goron City (carved reddish-brown volcanic cavern rock walls, stone counter, subterranean torchlit cave)",
    "vr_IPVR_static": "Back Alley House / Richard's House interior (plaster walls, wooden floor planks, fireplace, table, shelves, cozy medieval home)",
    "vr_K3VR_static": "House of Twins interior in Kokiri Forest (hollow tree trunk bark walls, wooden floor, mossy earthy ground, rustic forest home)",
    "vr_K4VR_static": "Mido's House interior in Kokiri Forest (hollow tree trunk bark walls, wooden rings floor, red rug, Kokiri forest house)",
    "vr_K5VR_static": "Saria's House interior in Kokiri Forest (hollow tree trunk bark walls, white fabric drapes, white circular lace rug, warm Kokiri house)",
    "vr_KHVR_static": "Know-It-All Brothers' House interior in Kokiri Forest (hollow tree trunk bark walls, glowing wooden skylight ceiling, rustic forest cabin)",
    "vr_KKRVR_static": "Carpenters' House interior in Kakariko Village (plaster walls, rustic wooden plank floor, bed, cooking hearth, shelves, medieval cottage)",
    "vr_KR3VR_static": "Back Alley House interior in Hyrule Castle Town (plaster walls, wooden plank floor, paintings, pots, cozy dim medieval room)",
    "vr_KSVR_static": "Kokiri Shop interior in Kokiri Forest (rough tree-bark walls, curved wooden shop counter, warm woodland shop lighting)",
    "vr_LBVR_static": "Impa's Cow House / Back Room interior in Kakariko Village (rustic timber shelves, wooden plank floor, stone stairs, barn stalls)",
    "vr_LHVR_static": "Link's House interior in Kokiri Forest (hollow tree trunk bark walls, doorway curtain, wooden floor rings, bed, table, warm forest home)",
    "vr_MDVR_static": "Hyrule Castle Town Market Square, daytime (360-degree medieval town square panorama: half-timbered shops, red-tile roofs, Temple of Time spires in distance, cobblestone plaza, sunny blue sky with clouds)",
    "vr_MLVR_static": "Lon Lon Ranch Stable interior (rustic wooden log-and-plank barn walls, wooden ceiling beams, stalls, warm ranch barn lighting)",
    "vr_MNVR_static": "Hyrule Castle Town Market Square, nighttime (360-degree moonlit medieval town square panorama: half-timbered shops with warm glowing yellow windows, Temple of Time spires, cobblestone plaza, dark indigo night sky)",
    "vr_NSVR_static": "Bombchu Shop interior in Back Alley (medieval stone-and-wood shop, curved wooden counter, shelves with jars/bottles, cozy dim light)",
    "vr_RUVR_static": "Hyrule Castle Town Market Square in Adult Link's ruined era (360-degree ruined medieval town square: crumbling grey-brown stone buildings, ruined Temple of Time spires, cracked cobblestone rubble, ominous dark purple-red stormy sky)",
    "vr_SP1a_static": "Hyrule Castle Town Bazaar interior (medieval stone walls, dark wooden counter, lanterns, quiet rustic shop)",
    "vr_TTVR_static": "Carpenters' Tent interior in Gerudo Valley (canvas tent walls, ornate red-and-gold woven rugs, wooden chest/pots, warm lantern glow)",
    "vr_ZRVR_static": "Zora Shop interior in Zora's Domain (wet mossy cavern rock walls, carved stone shop counter, cool aqua-tinted cave lighting)",
}

def build_prompt(entry: dict) -> str:
    vr = entry["vr"]
    desc = ROOM_DESCS.get(vr, "Ocarina of Time indoor pre-rendered 360-degree room panorama")
    img_path = entry["input"]
    w = entry["active_w"] + entry["pad_left"] + entry["pad_right"]
    h = entry["active_h"]
    return (
        f"Edit/restore the input wide panoramic strip `{img_path}` ({w}x{h} pre-rendered 1998 N64 360-degree "
        f"cubemap panorama strip from The Legend of Zelda: Ocarina of Time: {desc}) into a crisp, seamless, "
        f"high-resolution wide HD restoration.\n\n"
        f"CRITICAL CONSTRAINTS:\n"
        f"- STRICTLY preserve exact pixel geometry, horizontal perspective, vertical edges, rooflines, counters, "
        f"doorways, windows, floorboards, lighting direction, time-of-day mood, and color palette across the ENTIRE "
        f"width of the image. This strip will be sliced directly back onto a 3D skybox cube, so NOTHING may shift, "
        f"crop, zoom, pad with borders, or be added/removed.\n"
        f"- Keep the image completely edge-to-edge full bleed with NO borders, NO letterboxing, and NO visible "
        f"vertical seam in the center.\n"
        f"- Remove all 1998 8-bit palette dithering, pixelation, and blur; restore sharp, clean, natural late-90s "
        f"pre-rendered CGI textures (masonry, timber, cobblestones, bark, wood planks, fabric, sky).\n"
        f"- Output wide panoramic aspect ratio (~2:1 / 16:9 matching the input strip's exact framing). "
        f"Return ONLY the saved image file path."
    )

def extract_path(text: str) -> str:
    m = re.search(r"(/[^\s`'\"<>]+\.(?:jpg|jpeg|png|webp))", text, re.IGNORECASE)
    return m.group(1) if m else text.strip()

async def run_one(entry: dict):
    item_id = entry["id"]
    prompt = build_prompt(entry)
    for attempt in (1, 2):
        try:
            res = await agent(
                prompt,
                schema={"type": "string"},
                role=f"Restore {item_id}",
                type_name="image-generator",
            )
            out_path = extract_path(res)
            if pathlib.Path(out_path).exists():
                log(f"OK [{item_id}] -> {out_path}")
                return {**entry, "status": "ok", "output": out_path}
            log(f"WARN [{item_id}] attempt {attempt} path not found in response: {res[:120]}")
        except Exception as e:
            log(f"ERR [{item_id}] attempt {attempt}: {e}")
    return {**entry, "status": "failed", "output": None}

items = json.loads(MANIFEST_IN.read_text())
phase(f"Restore {len(items)} seamless vr_*_static panorama pairs")
results = []
BATCH_SIZE = 6
for i in range(0, len(items), BATCH_SIZE):
    batch = items[i:i + BATCH_SIZE]
    log(f"Starting VR batch {i // BATCH_SIZE + 1} ({len(batch)} strips)...")
    batch_res = await parallel(batch, run_one)
    results.extend(batch_res)
    OUT_MANIFEST.write_text(json.dumps(results, indent=2))

ok_count = sum(1 for r in results if r["status"] == "ok")
log(f"Finished VR panorama batch: {ok_count}/{len(results)} succeeded.")
print(json.dumps({"ok": ok_count, "total": len(results), "failed": [r["id"] for r in results if r["status"] != "ok"]}))
