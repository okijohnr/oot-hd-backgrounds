# OoT HD Pre-Rendered Backgrounds — a Ship of Harkinian mod

New HD versions of every pre-rendered background in *The Legend of Zelda: Ocarina of Time*
(the Castle Town Market, the back alleys, the Temple of Time exterior, and every shop and
house interior), made with current diffusion-based image restoration. It's a small override
pack for [Ship of Harkinian](https://github.com/HarbourMasters/Shipwright) that sits on top
of [OoT Reloaded](https://github.com/GhostlyDark/OoT-Reloaded) and replaces **only** its
pre-rendered backgrounds.

![Market Back Alley: original vs OoT Reloaded vs this mod](docs/artifacts_market_alley_wall.jpg)

**[⬇ Download the mod from Releases](https://github.com/okijohnr/oot-hd-backgrounds/releases/latest)**

---

## Why this exists

Unlike most of *Ocarina of Time*, a handful of areas aren't real 3D: they're **pre-rendered
2D images** with Link and the NPCs drawn on top. That covers the Castle Town Market, its back
alleys, the Temple of Time exterior, and nearly every shop and house interior. Nintendo
rendered these offline in 1998, then stored them in the cartridge as **320×240 JPEGs** to
save space. As a result, the source images are:

- **Tiny.** 320×240 shown on a 1080p or 4K screen is a 4–9× enlargement.
- **Already compressed.** JPEG blocking, ringing and smeared colour were baked in before any
  upscaling started.
- **Full of fine detail.** Foliage, brickwork, window bars, signs and props are exactly what
  low resolution and JPEG compression destroy first.

[OoT Reloaded](https://github.com/GhostlyDark/OoT-Reloaded) is the standard HD texture pack for
SoH, and its hand-made and curated textures are excellent. Its pre-rendered backgrounds,
though, come from the AI upscalers available when the pack was made: single-image
super-resolution models that sharpen whatever pixels they're given. Fed a tiny, JPEG-damaged
image, those models amplify the damage as well as the detail, and produce a familiar set of
artifacts:

| Artifact | What it looks like in-game |
|---|---|
| **"Oil-painting" smearing** | Stone walls and cobbles turn into blotchy patches of paint with no brick or mortar structure |
| **Worm / noodle texture** | Tree bark, foliage and ivy become squiggly, melted shapes |
| **Liquified fine geometry** | Window bars, railings and wood trim bend, merge or dissolve |
| **Amplified JPEG noise** | The original compression blocks and ringing get sharpened into fake texture |
| **Halos and over-sharpening** | Bright outlines around high-contrast edges, harsh crunchy micro-detail |

You can see them clearly in the Market Back Alley at full resolution. Left to right: the original
320×240 background (nearest-neighbour 4× so the real pixels are visible), OoT Reloaded v11 HD, and
this mod:

![Foliage and bark: original vs OoT Reloaded vs this mod](docs/artifacts_market_alley_foliage.jpg)
![Stone wall and window bars: original vs OoT Reloaded vs this mod](docs/artifacts_market_alley_wall.jpg)

*(The OoT Reloaded crops come from its `.o2r` decoded to a quality-100 JPEG, so the artifacts
shown are its own and not added by recompression.)*

Image restoration has improved a lot since then. **Diffusion-based restoration models** such as
SeedVR2 don't just sharpen pixels; they've learned what real stone, wood, leaves and fabric look
like, so they can rebuild plausible fine detail from a damaged input while keeping the original
composition, lighting and colours. This project re-does every background with those tools, and
checks that nothing moved so the 3D collision still lines up.

---

## What's in the mod

**102 assets, every one verified pixel-aligned (+0, +0) with the original:**

- **35 fixed-camera 2D backgrounds**: 320×240 → **1280×960**
  (`OTEX` v1 `RGBA32`, `HByteScale=8.0`, `VPixelScale=4.0`)
- **67 `vr_*_static` 360° panorama tiles across 22 rooms**: Castle Town Market (Day / Night /
  Ruins), shops, houses and other rotating-camera rooms. These are restored as whole
  multi-panel strips (506×249 → 2024×996 / 570×249 → 2280×996), so the model sees the full
  panorama with 360° wraparound context, then sliced back into seamless 1024×1024 tiles with
  cosine-feathered seams and edge-bleed padding (`HByteScale=16.0`, `VPixelScale=4.0`).

### Which model made which scene

No single model won everywhere, so the final pack ("Best of Both") cherry-picks per scene:

| Model | Used for | Why |
|---|---|---|
| **SeedVR2-7B Sharp FP16** (local) | 28 fixed backgrounds + all 67 panorama tiles | Most faithful to the 1998 lighting and colours (wavelet colour reconstruction), natural organic textures (stone, wood, foliage), and consistent across scene transitions and panoramas |
| **Nano Banana** (Gemini image model) | Temple of Time Exterior (all 6 angles: Day / Night / Ruins) and the Happy Mask Shop | Best at rebuilding meaning in tiny details, such as the golden Triforce crest above the Temple door and the stylised mask-shop facade and sign |

The `z_` prefix makes SoH load it **after** `OoT_Reloaded_v11.0.0_HD.o2r`, so it overrides only the
pre-rendered backgrounds. Every other Reloaded texture stays as-is.

> **Why is it 255 MB?** SoH's `OTEX` v1 format stores uncompressed RGBA32: 35 backgrounds at
> 1280×960 (~172 MB) plus 67 panorama tiles at 1024×1024 (~268 MB) come to about 440 MB raw,
> or ~255 MB zipped. That's the floor for this resolution.

---

## Installation

1. Install [Ship of Harkinian](https://github.com/HarbourMasters/Shipwright) (9.x) and generate
   your `oot.o2r` from your own legally-owned ROM, as usual.
2. Install [OoT Reloaded](https://github.com/GhostlyDark/OoT-Reloaded) (v11, the SoH `.o2r` HD
   build). This mod is designed to sit on top of it. It also works without Reloaded, but then
   only the backgrounds are HD.
3. Download **`z_OoT_HD_Backgrounds_BestOfBoth.o2r`** from
   [Releases](https://github.com/okijohnr/oot-hd-backgrounds/releases/latest) and put it in your
   SoH `mods` folder:
   - **Linux:** `~/.local/share/soh/mods/`
   - **Android** (e.g. Retroid Pocket 5): `/sdcard/SOH/mods/`
   - **Windows / macOS:** the `mods` folder in your SoH directory
4. Make sure it loads **after** Reloaded. If your `shipofharkinian.json` lists mods explicitly:
   ```json
   "EnabledMods": "OoT_Reloaded_v11.0.0_HD|z_OoT_HD_Backgrounds_BestOfBoth"
   ```
5. Launch SoH. If HD textures don't show, check that *Alternate Assets* is enabled
   (the **Tab** key toggles it on PC).

The release notes list the file's SHA-256 so you can verify your download.

---

## How it was made

1. **Extract** the 35 fixed backgrounds and all `vr_*_static` panorama tiles from the ROM.
2. **Stitch** each multi-panel panorama at its exact active-pixel bounds (no white-border seams),
   adding wraparound context from the opposite end for the edge panels.
3. **Restore** with diffusion models:
   - **SeedVR2-7B Sharp FP16**, run locally (PyTorch on ROCm, RX 7900 XTX, ~12 s per 1280×960
     scene), with wavelet colour reconstruction so the output keeps the original palette.
   - **Nano Banana** (Gemini image API) for the scenes where semantic reconstruction clearly
     won.
4. **Verify** every asset: downscale back to the original resolution and brute-force search
   for any shift. All 102 assets land at **(+0, +0)**, with mean absolute error vs the original
   of roughly 3.6–10.8 (out of 255). That matters because the 3D collision Link walks on is
   fixed to the original image; a background that drifts even a few pixels makes him walk "on air".
5. **Pack** each image as an `OTEX` v1 resource into a `.o2r` archive, with paths matched 1:1 to
   OoT Reloaded's layout so the overrides land on the right assets.

### Models that were evaluated

All of these were run on the same scenes. The interactive comparison page
(`compare_web/model_comparison.html`; clone the repo and open it in a browser) has
before/after sliders for 12 scenes.

| Model | Result |
|---|---|
| OoT Reloaded v11 (baseline) | Earlier-generation upscale with the artifacts described above |
| 4xNomos8k ATD (JPEG-aware SR) | Cleaner than Reloaded, but still invents "AI texture" and smooths fine detail |
| 4xRealWebPhoto v4 DAT2 | Closest numerically to the original, but soft, with smeared foliage |
| Qwen-Image-Edit 2511 | Rejected: re-composes the image (shifted by a pixel, MAE ≈ 42), which breaks collision alignment |
| SeedVR2-7B INT8 (Vulkan) | Good, but slightly worse than FP16 for the same cost |
| **SeedVR2-7B Sharp FP16** | **Chosen base model**: faithful, consistent, aligned |
| **Nano Banana** | **Chosen for select scenes**: best semantic detail, occasionally re-lights a scene |

### Scripts

| Script | Purpose |
|---|---|
| `build_o2r.py` | Alignment verification, panorama tile slicing, contact sheets, and `OTEX` v1 `.o2r` packing |
| `workflow_fixed32.py` / `workflow_vr36.py` | Nano Banana batch restoration workflows (fixed backgrounds / panoramas) |
| `bench_sdcpp.py`, `test_qwen_edit.py` | Benchmarks for `stable-diffusion.cpp` and Qwen-Image-Edit (both rejected) |
| `compare_web/model_comparison.html` | Standalone interactive model comparison page |

### Model weights (not included)

- **SeedVR2-7B Sharp FP16:** `seedvr2_ema_7b_sharp_fp16.safetensors` + `ema_vae_fp16.safetensors`,
  from [numz/SeedVR2_comfyUI](https://huggingface.co/numz/SeedVR2_comfyUI) on Hugging Face. Run
  with the CLI from
  [numz/ComfyUI-SeedVR2_VideoUpscaler](https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler).
  The original model is [ByteDance-Seed/SeedVR](https://github.com/ByteDance-Seed/SeedVR).
- **Comparison baselines:** `4xNomos8k_atd_jpg` and `4xRealWebPhoto_v4_dat2` (open-weights
  super-resolution models).

---

## Known limitations

- **Fixed backgrounds stay 4:3.** In widescreen, SoH draws the 35 fixed-camera backgrounds in a
  centred 4:3 box with black bars (`Room_DrawBackground2D`). Filling 16:9 would need new image
  content *and* a patched SoH build. The 360° panorama rooms are projected and already fill 16:9.
- **AI restoration isn't the original art.** Details are reconstructed, not recovered. Every scene
  was checked for alignment and reviewed by eye, but in a few spots the model's guess at a
  tiny texture may differ from what the 1998 artists rendered.

---

## Credits

- **[HarbourMasters](https://github.com/HarbourMasters/Shipwright)**, for Ship of Harkinian and the
  `.o2r` / `OTEX` resource format.
- **[GhostlyDark](https://github.com/GhostlyDark/OoT-Reloaded)**, for OoT Reloaded, which this mod is
  built to complement. Its asset paths were the reference for this pack's layout.
- **[ByteDance Seed](https://github.com/ByteDance-Seed/SeedVR)**, for SeedVR2, and
  **[numz](https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler)**, for the inference CLI and
  converted weights.
- **Google**, for Nano Banana (Gemini image generation).

---

## Legal

This is an unofficial fan project. **No ROM, game code or emulator is distributed here.** You must
supply your own legally-owned copy of *Ocarina of Time*. The background textures are derivative
works of assets © Nintendo; if you are a rights holder and want any asset removed, please open an
issue. *The Legend of Zelda* and *Ocarina of Time* are trademarks of Nintendo. This project is not
affiliated with or endorsed by Nintendo.

The code in this repository (scripts, packing tools and comparison page) is MIT-licensed; see
`LICENSE`. The restored image assets and `.o2r` pack are provided as-is for personal use, and all
rights in the underlying game assets belong to Nintendo.
