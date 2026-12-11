#!/usr/bin/env python3
"""Two-stage Qwen-Image-Edit-2511 (Q5_K_M GGUF) test on 24GB RX 7900 XTX (ROCm)."""

import gc
import pathlib
import time
import torch
from PIL import Image, ImageChops, ImageStat, ImageDraw
from huggingface_hub import hf_hub_download, snapshot_download
from diffusers import (
    QwenImageEditPlusPipeline,
    QwenImageTransformer2DModel,
    GGUFQuantizationConfig,
)
from diffusers.pipelines.qwenimage.pipeline_qwenimage_edit_plus import (
    CONDITION_IMAGE_SIZE,
    calculate_dimensions,
)

ROOT = pathlib.Path("/var/home/okijohnr/Projects/oot-hd-backgrounds")
MODEL_DIR = ROOT / "models" / "qwen-image-edit-2511-base"
GGUF_DIR = ROOT / "models" / "qwen-image-edit-2511-gguf"
OUT_DIR = ROOT / "samples_qwen"
EMB_DIR = ROOT / "qwen_embeds_test"
OUT_DIR.mkdir(parents=True, exist_ok=True)
EMB_DIR.mkdir(parents=True, exist_ok=True)

print("=== Step 1: Downloading Qwen-Image-Edit-2511 components (excluding 40GB bf16 transformer) ===", flush=True)
t0 = time.time()
snapshot_download(
    repo_id="Qwen/Qwen-Image-Edit-2511",
    local_dir=str(MODEL_DIR),
    ignore_patterns=["transformer/*", "transformer/**"],
)
gguf_path = hf_hub_download(
    repo_id="unsloth/Qwen-Image-Edit-2511-GGUF",
    filename="qwen-image-edit-2511-Q5_K_M.gguf",
    local_dir=str(GGUF_DIR),
)
print(f"Downloads complete in {time.time() - t0:.1f}s -> {gguf_path}", flush=True)

# Prepare test jobs (using clean DAT2 upscales for fixed scenes, and raw strip for vr_MDVR_static)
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
NEG_PROMPT = "blurry, low resolution, JPEG artifacts, oil painting smudge, deformed geometry, shifted objects, borders, frame, watermark"

print("=== Step 2 (Stage 1): Encoding prompts on GPU with Qwen2.5-VL-7B ===", flush=True)
t1 = time.time()
enc_pipe = QwenImageEditPlusPipeline.from_pretrained(
    str(MODEL_DIR),
    transformer=None,
    vae=None,
    torch_dtype=torch.bfloat16,
)
enc_pipe.text_encoder.to("cuda")

for job in JOBS:
    img = Image.open(job["input"]).convert("RGB")
    cw, ch = calculate_dimensions(CONDITION_IMAGE_SIZE, img.width / img.height)
    cond_img = enc_pipe.image_processor.resize(img, ch, cw)
    with torch.inference_mode():
        pe, pem = enc_pipe.encode_prompt(
            prompt=job["prompt"],
            image=[cond_img],
            device="cuda",
            max_sequence_length=512,
        )
        npe, npem = enc_pipe.encode_prompt(
            prompt=NEG_PROMPT,
            image=[cond_img],
            device="cuda",
            max_sequence_length=512,
        )
    torch.save(
        {
            "prompt_embeds": pe.cpu(),
            "prompt_embeds_mask": pem.cpu() if pem is not None else None,
            "negative_prompt_embeds": npe.cpu(),
            "negative_prompt_embeds_mask": npem.cpu() if npem is not None else None,
        },
        EMB_DIR / f"{job['id']}.pt",
    )
    print(f"  Encoded {job['id']} -> embeds {tuple(pe.shape)}", flush=True)

del enc_pipe
gc.collect()
torch.cuda.empty_cache()
print(f"Stage 1 finished in {time.time() - t1:.1f}s; VRAM freed.", flush=True)

print("=== Step 3 (Stage 2): Loading Qwen-Image-Edit-2511 Q5_K_M GGUF + VAE onto 24GB RX 7900 XTX ===", flush=True)
t2 = time.time()
qcfg = GGUFQuantizationConfig(compute_dtype=torch.bfloat16)
transformer = QwenImageTransformer2DModel.from_single_file(
    gguf_path,
    config=str(MODEL_DIR / "transformer") if (MODEL_DIR / "transformer").exists() else "Qwen/Qwen-Image-Edit-2511",
    subfolder=None if (MODEL_DIR / "transformer").exists() else "transformer",
    quantization_config=qcfg,
    torch_dtype=torch.bfloat16,
)
gen_pipe = QwenImageEditPlusPipeline.from_pretrained(
    str(MODEL_DIR),
    transformer=transformer,
    text_encoder=None,
    torch_dtype=torch.bfloat16,
)
gen_pipe.to("cuda")
gen_pipe.vae.enable_tiling()
print(f"Model loaded onto GPU in {time.time() - t2:.1f}s (VRAM alloc={torch.cuda.memory_allocated()/1e9:.2f} GB)", flush=True)

for job in JOBS:
    ts = time.time()
    emb = torch.load(EMB_DIR / f"{job['id']}.pt", map_location="cuda")
    img = Image.open(job["input"]).convert("RGB")
    gen = torch.Generator(device="cuda").manual_seed(42)
    with torch.inference_mode():
        out = gen_pipe(
            image=[img],
            prompt_embeds=emb["prompt_embeds"],
            prompt_embeds_mask=emb["prompt_embeds_mask"],
            negative_prompt_embeds=emb["negative_prompt_embeds"],
            negative_prompt_embeds_mask=emb["negative_prompt_embeds_mask"],
            width=job["width"],
            height=job["height"],
            num_inference_steps=28,
            true_cfg_scale=4.0,
            generator=gen,
        ).images[0]
    out_p = OUT_DIR / f"qwen2511_{job['id']}.png"
    out.save(out_p)
    # Check alignment vs original
    im_o = Image.open(job["orig"]).convert("RGB")
    ow, oh = im_o.size
    out_small = out.resize((ow, oh), Image.Resampling.LANCZOS)
    best = (1e9, 0, 0)
    for dx in range(-5, 6):
        for dy in range(-5, 6):
            sh = ImageChops.offset(out_small, dx, dy)
            box = (6, 6, ow - 6, oh - 6)
            diff = ImageChops.difference(im_o.crop(box), sh.crop(box))
            mae = sum(ImageStat.Stat(diff).mean) / 3.0
            if mae < best[0]:
                best = (mae, dx, dy)
    print(f"  Generated {out_p.name} {out.size} in {time.time() - ts:.1f}s | shift=({best[1]:+d},{best[2]:+d}) mae={best[0]:.2f}", flush=True)

# Build side-by-side comparison vs Nano Banana for temple_exterior & market_alley
for tag in ["temple_exterior", "market_alley"]:
    nb = Image.open(ROOT / f"samples/nanobanana_{tag}.jpg").convert("RGB").resize((960, 720), Image.Resampling.LANCZOS)
    qw = Image.open(OUT_DIR / f"qwen2511_{tag}.png").convert("RGB").resize((960, 720), Image.Resampling.LANCZOS)
    cmp = Image.new("RGB", (1920, 720))
    cmp.paste(nb, (0, 0))
    cmp.paste(qw, (960, 0))
    d = ImageDraw.Draw(cmp)
    d.rectangle([12, 12, 360, 44], fill=(0, 0, 0))
    d.text((22, 22), "Nano Banana HD Restoration", fill=(255, 255, 100))
    d.rectangle([972, 12, 1460, 44], fill=(0, 0, 0))
    d.text((982, 22), "Local Qwen-Image-Edit-2511 (Q5_K_M, RX 7900 XTX)", fill=(120, 255, 120))
    d.line([(960, 0), (960, 720)], fill=(255, 255, 255), width=3)
    cmp.save(ROOT / f"comparisons/nb_vs_qwen2511_{tag}.jpg", quality=93)

print("ALL TEST SAMPLES COMPLETE!", flush=True)
