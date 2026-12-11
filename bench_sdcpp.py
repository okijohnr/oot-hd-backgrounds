#!/usr/bin/env python3
"""Benchmark Qwen-Image-Edit-2511 (Q5_K_M GGUF) via native Vulkan stable-diffusion.cpp."""

import os
import pathlib
import subprocess
import time
from PIL import Image, ImageChops, ImageStat, ImageDraw

ROOT = pathlib.Path("/var/home/okijohnr/Projects/oot-hd-backgrounds")
SD_DIR = ROOT / "sdcpp"
SD_CLI = SD_DIR / "sd-cli"
DIFF_MODEL = ROOT / "models/qwen-image-edit-2511-gguf/qwen-image-edit-2511-Q5_K_M.gguf"
VAE_MODEL = ROOT / "models/qwen-image-edit-2511-base/vae/diffusion_pytorch_model.safetensors"
LLM_MODEL = ROOT / "models/qwen25vl-gguf/Qwen2.5-VL-7B-Instruct-Q4_K_M.gguf"
LLM_VISION = ROOT / "models/qwen25vl-gguf/mmproj-F16.gguf"
OUT_DIR = ROOT / "samples_qwen"
OUT_DIR.mkdir(parents=True, exist_ok=True)

JOBS = [
    {
        "id": "temple_exterior",
        "input": str(ROOT / "samples/dat2_webphoto_temple_exterior.png"),
        "orig": str(ROOT / "originals_named/scenes/shared/shrine_scene/shrine_room_0Background_007AF0.png"),
        "width": 1280,
        "height": 960,
        "prompt": (
            "Restore this 1998 pre-rendered N64 background from Ocarina of Time (Temple of Time exterior courtyard, daytime) "
            "into crisp native HD CGI. Strictly preserve exact camera perspective, geometry, building proportions, arched doorway, "
            "golden Triforce crest above the door, rose window, Death Mountain, stone steps, pools, trees, lighting, and color palette. "
            "Do not move, resize, add, or remove any object. Render sharp weathered medieval stone masonry, wooden doors, foliage, and clean sky."
        ),
    },
    {
        "id": "market_alley",
        "input": str(ROOT / "samples/dat2_webphoto_market_alley.png"),
        "orig": str(ROOT / "originals_named/scenes/shared/market_alley_scene/market_alley_room_0Background_000120.png"),
        "width": 1280,
        "height": 960,
        "prompt": (
            "Restore this 1998 pre-rendered N64 background from Ocarina of Time (Hyrule Castle Town Back Alley, daytime) "
            "into crisp native HD CGI. Strictly preserve exact camera perspective, geometry, building edges, rooflines, doorways, "
            "windows, clothesline, barrels, bottles, crates, tree, lighting, and color palette. Do not move, resize, add, or remove any object. "
            "Render sharp cobblestones, terracotta roof tiles, stucco plaster, dark timber framing, wood barrels, ceramic jugs, and crisp leaves."
        ),
    },
    {
        "id": "vr_MDVR_p12",
        "input": str(ROOT / "vr_pair_inputs/vr_MDVR_static_p12.png"),
        "orig": str(ROOT / "vr_pair_inputs/vr_MDVR_static_p12.png"),
        "width": 1536,
        "height": 672,
        "prompt": (
            "Restore this wide 1998 pre-rendered N64 360-degree panorama strip from Ocarina of Time (Hyrule Castle Town Market Square, daytime) "
            "into crisp native HD CGI. Strictly preserve exact horizontal perspective, framing, edge-to-edge full bleed with no borders, "
            "all building silhouettes, roofs, Temple of Time spires, cobblestone plaza, blue sky with clouds, lighting, and colors. "
            "Do not shift, crop, zoom, add, or remove anything."
        ),
    },
]

env = os.environ.copy()
env["LD_LIBRARY_PATH"] = f"{SD_DIR}:{env.get('LD_LIBRARY_PATH', '')}"

for job in JOBS:
    out_p = OUT_DIR / f"qwen2511_{job['id']}.png"
    cmd = [
        str(SD_CLI),
        "--diffusion-model", str(DIFF_MODEL),
        "--vae", str(VAE_MODEL),
        "--llm", str(LLM_MODEL),
        "--llm_vision", str(LLM_VISION),
        "--model-args", "qwen_image_zero_cond_t=true",
        "-r", job["input"],
        "-p", job["prompt"],
        "-n", "blurry, low resolution, JPEG artifacts, oil painting smudge, deformed geometry, shifted objects, borders, frame",
        "--cfg-scale", "2.5",
        "--sampling-method", "euler",
        "--flow-shift", "3",
        "--steps", "20",
        "--vae-tiling",
        "--offload-to-cpu",
        "-W", str(job["width"]),
        "-H", str(job["height"]),
        "--seed", "42",
        "-o", str(out_p),
    ]
    print(f"\n=== Running {job['id']} ({job['width']}x{job['height']}) ===", flush=True)
    t0 = time.time()
    subprocess.run(cmd, env=env, check=True)
    dt = time.time() - t0
    im_o = Image.open(job["orig"]).convert("RGB")
    im_out = Image.open(out_p).convert("RGB")
    ow, oh = im_o.size
    out_small = im_out.resize((ow, oh), Image.Resampling.LANCZOS)
    best = (1e9, 0, 0)
    for dx in range(-5, 6):
        for dy in range(-5, 6):
            sh = ImageChops.offset(out_small, dx, dy)
            box = (6, 6, ow - 6, oh - 6)
            diff = ImageChops.difference(im_o.crop(box), sh.crop(box))
            mae = sum(ImageStat.Stat(diff).mean) / 3.0
            if mae < best[0]:
                best = (mae, dx, dy)
    print(f"DONE {job['id']} in {dt:.1f}s | out={im_out.size} | shift=({best[1]:+d},{best[2]:+d}) mae={best[0]:.2f}", flush=True)

for tag in ["temple_exterior", "market_alley"]:
    nb = Image.open(ROOT / f"samples/nanobanana_{tag}.jpg").convert("RGB").resize((960, 720), Image.Resampling.LANCZOS)
    qw = Image.open(OUT_DIR / f"qwen2511_{tag}.png").convert("RGB").resize((960, 720), Image.Resampling.LANCZOS)
    cmp = Image.new("RGB", (1920, 720))
    cmp.paste(nb, (0, 0))
    cmp.paste(qw, (960, 0))
    d = ImageDraw.Draw(cmp)
    d.rectangle([12, 12, 360, 44], fill=(0, 0, 0))
    d.text((22, 22), "Nano Banana HD Restoration", fill=(255, 255, 100))
    d.rectangle([972, 12, 1540, 44], fill=(0, 0, 0))
    d.text((982, 22), "Local Qwen-Image-Edit-2511 (Q5_K_M Vulkan, RX 7900 XTX)", fill=(120, 255, 120))
    d.line([(960, 0), (960, 720)], fill=(255, 255, 255), width=3)
    cmp.save(ROOT / f"comparisons/nb_vs_qwen2511_{tag}.jpg", quality=93)

print("\nALL 3 BENCHMARK RENDERS COMPLETE!", flush=True)
