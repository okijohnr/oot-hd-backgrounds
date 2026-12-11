# OoT HD Pre-Rendered Backgrounds — Ship of Harkinian Override Mod

HD restoration of every pre-rendered background in *The Legend of Zelda: Ocarina of Time*,
packaged as a standalone [Ship of Harkinian](https://github.com/HarbourMasters/Shipwright)
(`.o2r`) mod that layers on top of
[OoT Reloaded](https://github.com/GhostlyDark/OoT-Reloaded-SoH).

**102 assets, all pixel-aligned (+0, +0) with the originals:**

- **35 fixed-camera 2D backgrounds** — restored from 320×240 to crisp 1280×960
  (`OTEX` v1 `RGBA32`, `HByteScale=8.0`, `VPixelScale=4.0`)
- **67 `vr_*_static` 360° panorama tiles across 22 rooms** (Hyrule Castle Town Market
  Day/Night/Ruins, shops, houses, C-Up rooms…) — restored as multi-panel strips
  (506×249 → 2024×996 / 570×249 → 2280×996) with 360° wraparound context,
  cosine-feathered seams and edge-bleed padding, sliced back to seamless 1024×1024 tiles
  (`HByteScale=16.0`, `VPixelScale=4.0`)

## Download

Grab **`z_OoT_HD_Backgrounds_BestOfBoth.o2r`** (255 MB) from the
[Releases page](https://github.com/okijohnr/oot-hd-backgrounds/releases) — the mod file
itself is distributed as a release asset rather than kept in git, so the repo stays light.

### What's in the mod

Temple of Time Exterior (all 6 angles) + Happy Mask
Shop restored with **Nano Banana** (Gemini); everything else with **SeedVR2-7B Sharp FP16**.
It loads *after* `OoT_Reloaded_v11.0.0_HD.o2r` (the `z_` prefix sorts it last) and overrides
only the pre-rendered backgrounds, keeping the rest of OoT Reloaded intact.

> The file is 255 MB because `OTEX` v1 stores uncompressed RGBA32: 35 backgrounds at
> 1280×960 (~172 MB) + 67 VR tiles at 1024×1024 (~268 MB) ≈ 440 MB raw, ~255 MB zipped.

## Installation

1. Drop the `.o2r` into your SoH mods folder:
   - Linux: `~/.local/share/soh/mods/`
   - Android (e.g. Retroid Pocket 5): `/sdcard/SOH/mods/`
2. Enable it **after** the base pack in `shipofharkinian.json`:
   `"EnabledMods": "OoT_Reloaded_v11.0.0_HD|z_OoT_HD_Backgrounds_BestOfBoth"`
3. Launch Ship of Harkinian with your own legally-owned OoT ROM.

## The restoration pipeline

1. **Extract** the original background textures and `vr_*_static` tiles from the ROM.
2. **Stitch** multi-panel VR panoramas at their exact active-pixel bounds (no white-border
   seams), with 360° wraparound context for the edge panels.
3. **Restore** with generative AI:
   - **Nano Banana** (Gemini image API) — best semantic reconstruction (e.g. the golden
     Triforce crest above the Temple of Time door, the diary in Dampé's shack).
   - **SeedVR2-7B Sharp FP16** (local, PyTorch ROCm, wavelet color reconstruction) —
     best 1998 lighting/color faithfulness and consistency; ~12 s per 1280×960 scene on an
     RX 7900 XTX.
4. **Verify** every asset: downscale + brute-force shift search confirms `(+0, +0)`
   alignment against the ROM original (MAE 3.6–10.8), so Link's 3D collision stays aligned.
5. **Pack** into `OTEX` v1 resources in a `.o2r` override archive with paths verified 1:1
   against OoT Reloaded's layout.

### Scripts

| Script | Purpose |
|---|---|
| `build_o2r.py` | Alignment verification, VR tile slicing, contact sheets, and `.o2r` OTEX v1 packing |
| `workflow_fixed32.py` / `workflow_vr36.py` | Nano Banana batch restoration workflows (fixed + VR panoramas) |
| `bench_sdcpp.py`, `test_qwen_edit.py` | Benchmarks for `stable-diffusion.cpp` and Qwen-Image-Edit (both rejected for quality/speed) |
| `compare_web/model_comparison.html` | Standalone interactive before/after model comparison page |

### Model weights (not included — open weights, download yourself)

- **SeedVR2-7B Sharp FP16**: `seedvr2_ema_7b_sharp_fp16.safetensors` + `ema_vae_fp16.safetensors`
  from the [SeedVR2 project](https://github.com/seedvr/SeedVR2) / Hugging Face
- Comparison baselines: `4xNomos8k_atd_jpg`, `4xRealWebPhoto_v4` (open-weights Real-ESRGAN variants)

## Known limitations

- The 35 fixed-camera 2D backgrounds remain **4:3 pillarboxed in widescreen** — Stock SoH
  hardcodes the background quad to the center 4:3 box (`Room_DrawBackground2D` fills the
  sides with black). True 16:9 extensions would require patching and rebuilding SoH.
  The 360° `vr_*_static` rooms are projected skyboxes and already fill 16:9 natively.

## Legal

This is an unofficial fan project. **No game ROM or emulator is distributed here.**
You must supply your own legally-owned copy of *Ocarina of Time*. All background textures
are derivative works of assets © Nintendo; if you are a rights holder and wish any asset
removed, please open an issue. *Zelda* and *Ocarina of Time* are trademarks of Nintendo.
Not affiliated with or endorsed by Nintendo.

Code in this repository (scripts, packing tools, comparison page) is MIT-licensed —
see `LICENSE`. The restored image assets and `.o2r` packs are provided as-is for
personal use, with all rights in the underlying game assets belonging to Nintendo.