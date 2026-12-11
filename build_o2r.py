#!/usr/bin/env python3
"""
Post-process SeedVR2-7B Sharp FP16 outputs, slice seamless 1024x1024 VR tiles,
verify pixel-exact alignment against ROM originals, generate contact sheets,
and pack a standalone Ship of Harkinian (.o2r) override mod.
"""

import argparse
import json
import math
import os
import struct
import zipfile
from collections import defaultdict

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.abspath(__file__))
OTEX_MAGIC = 0x4F544558  # 'OTEX'
OTR_ID = 0xDEADBEEFDEADBEEF
TEX_TYPE_RGBA32 = 1
TEX_FLAG_LOAD_AS_RAW = 1


def check_alignment(orig_rgb: np.ndarray, restored_rgb: np.ndarray, max_shift: int = 3):
    """Downscale restored to orig size and find best (dx, dy) pixel shift + MAE."""
    oh, ow = orig_rgb.shape[:2]
    down = np.asarray(
        Image.fromarray(restored_rgb).resize((ow, oh), Image.Resampling.LANCZOS),
        dtype=np.float32,
    )
    ref = orig_rgb.astype(np.float32)

    best = (999999.0, 0, 0)
    m = max_shift
    ref_crop = ref[m : oh - m, m : ow - m]
    for dy in range(-max_shift, max_shift + 1):
        for dx in range(-max_shift, max_shift + 1):
            cand = down[m + dy : oh - m + dy, m + dx : ow - m + dx]
            mae = float(np.mean(np.abs(ref_crop - cand)))
            if mae < best[0]:
                best = (mae, dx, dy)
    mae0 = float(np.mean(np.abs(ref_crop - down[m : oh - m, m : ow - m])))
    return best[1], best[2], mae0, best[0]


def pack_otex_v1(rgba_img: Image.Image, h_byte_scale: float, v_pixel_scale: float) -> bytes:
    """Serialize an RGBA PIL Image into Ship of Harkinian / Retro OTEX v1 binary resource."""
    rgba = rgba_img.convert("RGBA")
    w, h = rgba.size
    raw = rgba.tobytes("raw", "RGBA")
    assert len(raw) == w * h * 4

    # 64-byte OTR header matching libultraship ResourceLoader::ReadResourceInitDataBinary
    # 0x00: ByteOrder = 0 (Little)
    # 0x01: IsCustom = 1
    # 0x02..0x03: reserved = 0, 0
    # 0x04..0x07: Type = OTEX (0x4F544558)
    # 0x08..0x0B: ResourceVersion = 1 (Version::roy -> ResourceFactoryBinaryTextureV1)
    # 0x0C..0x13: Id = 0xDEADBEEFDEADBEEF
    # 0x14..0x3F: zero-padded to 64 bytes
    hdr = struct.pack(
        "<BBBBIIQ",
        0,
        1,
        0,
        0,
        OTEX_MAGIC,
        1,
        OTR_ID,
    ) + (b"\x00" * 44)
    assert len(hdr) == 64

    # OTEX v1 payload matching Fast::ResourceFactoryBinaryTextureV1::ReadResource
    body = struct.pack(
        "<IIIIffI",
        TEX_TYPE_RGBA32,
        w,
        h,
        TEX_FLAG_LOAD_AS_RAW,
        float(h_byte_scale),
        float(v_pixel_scale),
        len(raw),
    )
    return hdr + body + raw


def verify_otex_v1(blob: bytes, exp_w: int, exp_h: int, exp_hs: float, exp_vs: float):
    assert len(blob) == 64 + 28 + exp_w * exp_h * 4
    bo, custom, r0, r1, rtype, rver, rid = struct.unpack("<BBBBIIQ", blob[:20])
    assert bo == 0 and custom == 1 and r0 == 0 and r1 == 0
    assert rtype == OTEX_MAGIC and rver == 1 and rid == OTR_ID
    ttype, w, h, flags, hs, vs, dsize = struct.unpack("<IIIIffI", blob[64:92])
    assert ttype == TEX_TYPE_RGBA32
    assert (w, h) == (exp_w, exp_h)
    assert flags == TEX_FLAG_LOAD_AS_RAW
    assert math.isclose(hs, exp_hs, rel_tol=1e-5)
    assert math.isclose(vs, exp_vs, rel_tol=1e-5)
    assert dsize == exp_w * exp_h * 4


def cosine_ramp(n: int) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    return 0.5 - 0.5 * np.cos(np.pi * t)


def make_contact_sheet(items, cols, thumb_w, thumb_h, out_path):
    rows = math.ceil(len(items) / cols)
    pad = 8
    label_h = 22
    cell_w = thumb_w + pad
    cell_h = thumb_h + label_h + pad
    canvas = Image.new("RGB", (cols * cell_w + pad, rows * cell_h + pad), (18, 18, 22))
    draw = ImageDraw.Draw(canvas)
    for idx, (label, img) in enumerate(items):
        r, c = divmod(idx, cols)
        x = pad + c * cell_w
        y = pad + r * cell_h
        im = img.convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        canvas.paste(im, (x, y + label_h))
        draw.rectangle([x, y, x + thumb_w, y + label_h], fill=(32, 34, 42))
        draw.text((x + 5, y + 4), label[:52], fill=(235, 235, 240))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    canvas.save(out_path, quality=92)
    print(f"Saved contact sheet: {out_path} ({canvas.size[0]}x{canvas.size[1]})")


def process_fixed(use_nanobanana: bool = False, nb_scenes: set[str] | None = None):
    with open(os.path.join(ROOT, "fixed35_manifest.json")) as f:
        manifest = json.load(f)

    out_dir = os.path.join(ROOT, "batch_out_fixed")
    nb_dir = os.path.join(ROOT, "restored_fixed")
    if nb_scenes is not None:
        final_dir = os.path.join(ROOT, "final_fixed_cherry")
        mode_label = f"Cherry-picked (NB scenes: {sorted(nb_scenes)})"
    elif use_nanobanana:
        final_dir = os.path.join(ROOT, "final_fixed_hybrid")
        mode_label = "Hybrid (All Nano Banana + SeedVR2)"
    else:
        final_dir = os.path.join(ROOT, "final_fixed")
        mode_label = "SeedVR2-only"
    os.makedirs(final_dir, exist_ok=True)

    packed_entries = []
    sheet_items = []
    shifted = []
    nb_count = 0
    seed_count = 0

    print(f"\n=== Verifying {len(manifest)} Fixed-Camera Backgrounds [{mode_label}] ===")
    for item in manifest:
        scene_name = item["soh_rel"].split("/")[2]
        want_nb = (scene_name in nb_scenes) if nb_scenes is not None else use_nanobanana
        nb_path = None
        if want_nb:
            base = os.path.join(nb_dir, item["soh_rel"])
            for ext in (".png", ".jpg", ".jpeg"):
                if os.path.exists(base + ext):
                    nb_path = base + ext
                    break

        if nb_path is not None:
            src_tag = "NB"
            raw_img = Image.open(nb_path).convert("RGB")
            img = raw_img.resize((1280, 960), Image.Resampling.LANCZOS) if raw_img.size != (1280, 960) else raw_img
            nb_count += 1
        else:
            src_tag = "SV2"
            in_path = os.path.join(out_dir, item["flat_name"])
            if not os.path.exists(in_path):
                raise FileNotFoundError(f"Missing SeedVR2 output: {in_path}")
            img = Image.open(in_path).convert("RGB")
            if img.size != (1280, 960):
                raise ValueError(f"Unexpected size {img.size} for {in_path}")
            seed_count += 1

        orig = np.asarray(Image.open(item["orig_path"]).convert("RGB"))
        dx, dy, mae0, mae_best = check_alignment(orig, np.asarray(img))
        status = "OK" if (dx, dy) == (0, 0) else f"SHIFT({dx:+d},{dy:+d})"
        if (dx, dy) != (0, 0):
            shifted.append((item["soh_rel"], src_tag, dx, dy, mae0, mae_best))
        print(f"  [{src_tag:3s}] {item['soh_rel']:58s} 1280x960  {status:12s} mae={mae0:.2f}")

        # Save organized PNG copy
        dest = os.path.join(final_dir, item["soh_rel"] + ".png")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        img.save(dest)

        # Pack OTEX v1: 320x240 RGBA16 -> 1280x960 RGBA32 => hByteScale = 4 * (4/2) = 8.0, vPixelScale = 4.0
        blob = pack_otex_v1(img, h_byte_scale=8.0, v_pixel_scale=4.0)
        verify_otex_v1(blob, 1280, 960, 8.0, 4.0)
        arc_path = f"alt/{item['soh_rel']}"
        packed_entries.append((arc_path, blob))

        short_label = item["soh_rel"].replace("scenes/shared/", "")
        sheet_items.append((f"[{src_tag}] {short_label}", img))

    if nb_scenes is not None:
        sheet_name = "all35_fixed_cherry_sheet.jpg"
    elif use_nanobanana:
        sheet_name = "all35_fixed_hybrid_sheet.jpg"
    else:
        sheet_name = "all35_fixed_seedvr2_sheet.jpg"
    make_contact_sheet(
        sheet_items,
        cols=5,
        thumb_w=320,
        thumb_h=240,
        out_path=os.path.join(ROOT, "comparisons", sheet_name),
    )
    print(f"Fixed summary: {len(packed_entries)}/35 verified (NB={nb_count}, SeedVR2={seed_count}), shifted={len(shifted)}")
    if shifted:
        print("  Shifted items:", shifted)
    return packed_entries, nb_count, seed_count


def load_vr_strip(strip_id: str, pad_left: int) -> np.ndarray:
    folder = "batch_out_vr_570" if pad_left > 0 else "batch_out_vr_506"
    p = os.path.join(ROOT, folder, f"{strip_id}.png")
    if not os.path.exists(p):
        raise FileNotFoundError(f"Missing VR strip output: {p}")
    arr = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32)
    exp_w = 2280 if pad_left > 0 else 2024
    if arr.shape != (996, exp_w, 3):
        raise ValueError(f"Unexpected VR strip shape {arr.shape} for {p}, expected (996, {exp_w}, 3)")
    return arr


def build_vr_tile_1024(panel_rgb: np.ndarray, next_panel_rgb: np.ndarray | None) -> Image.Image:
    """Place active 1012x996 panel at (0,0) on 1024x1024 RGBA canvas with seamless right/bottom padding."""
    assert panel_rgb.shape == (996, 1012, 3)
    canvas = np.zeros((1024, 1024, 3), dtype=np.uint8)
    p_u8 = np.clip(np.round(panel_rgb), 0, 255).astype(np.uint8)
    canvas[:996, :1012] = p_u8

    # Right 12 columns (1012..1023): bleed from next panel if contiguous, else edge-clamp
    if next_panel_rgb is not None:
        nxt_u8 = np.clip(np.round(next_panel_rgb), 0, 255).astype(np.uint8)
        canvas[:996, 1012:1024] = nxt_u8[:, :12]
    else:
        canvas[:996, 1012:1024] = np.repeat(p_u8[:, 1011:1012], 12, axis=1)

    # Bottom 28 rows (996..1023): edge-clamp row 995 across full width
    canvas[996:1024, :] = np.repeat(canvas[995:996, :], 28, axis=0)
    return Image.fromarray(canvas, mode="RGB").convert("RGBA")


def process_vr():
    with open(os.path.join(ROOT, "vr_pairs_manifest.json")) as f:
        vr_manifest = json.load(f)

    by_vr = defaultdict(list)
    for item in vr_manifest:
        by_vr[item["vr"]].append(item)

    final_dir = os.path.join(ROOT, "final_vr")
    os.makedirs(final_dir, exist_ok=True)

    packed_entries = []
    room_previews = []
    shifted = []

    print(f"\n=== Slicing & Verifying 67 VR Panorama Tiles across {len(by_vr)} Rooms ===")
    for vr_name in sorted(by_vr.keys()):
        items = sorted(by_vr[vr_name], key=lambda x: x["id"])
        ids = [x["id"] for x in items]

        if len(items) == 1:
            # 2-panel room (p12)
            s12 = load_vr_strip(items[0]["id"], items[0]["pad_left"])
            panels = [
                (items[0]["panels"][0], s12[:, 0:1012]),
                (items[0]["panels"][1], s12[:, 1012:2024]),
            ]
            wraps = False
        elif len(items) == 2 and items[0]["pad_left"] == 0:
            # 3-panel room (p12 + p23)
            i12, i23 = items[0], items[1]
            s12 = load_vr_strip(i12["id"], 0)
            s23 = load_vr_strip(i23["id"], 0)
            p1 = s12[:, 0:1012]
            p2_a = s12[:, 1012:2024]
            p2_b = s23[:, 0:1012]
            p3 = s23[:, 1012:2024]

            # Smooth 128px cosine crossfade in the middle of P2 (x=448..576)
            # Left half of P2 comes from p12 (seamless with P1), right half from p23 (seamless with P3)
            p2 = p2_a.copy()
            mid_l, mid_r = 448, 576
            alpha = cosine_ramp(mid_r - mid_l)[None, :, None]
            p2[:, mid_l:mid_r] = (1.0 - alpha) * p2_a[:, mid_l:mid_r] + alpha * p2_b[:, mid_l:mid_r]
            p2[:, mid_r:] = p2_b[:, mid_r:]

            panels = [
                (i12["panels"][0], p1),
                (i12["panels"][1], p2),
                (i23["panels"][1], p3),
            ]
            wraps = False
        elif len(items) == 2 and items[0]["pad_left"] == 32:
            # 4-panel 360-degree room (p12 + p34, each padded 32*4=128px on left and right)
            i12, i34 = items[0], items[1]
            s12 = load_vr_strip(i12["id"], 32)
            s34 = load_vr_strip(i34["id"], 32)
            pad = 128

            # s12 = [ctx_P4 (128) | P1 (1012) | P2 (1012) | ctx_P3 (128)]
            ctx_p4 = s12[:, 0:pad]
            p1 = s12[:, pad : pad + 1012].copy()
            p2 = s12[:, pad + 1012 : pad + 2024].copy()
            ctx_p3 = s12[:, pad + 2024 : pad + 2024 + pad]

            # s34 = [ctx_P2 (128) | P3 (1012) | P4 (1012) | ctx_P1 (128)]
            ctx_p2 = s34[:, 0:pad]
            p3 = s34[:, pad : pad + 1012].copy()
            p4 = s34[:, pad + 1012 : pad + 2024].copy()
            ctx_p1 = s34[:, pad + 2024 : pad + 2024 + pad]

            # Symmetric W=64px cosine crossfade across P2|P3 and P4|P1 using overlapping context
            W = 64
            # Ramp 0 -> 0.5 on left side of seam, 0.5 -> 1.0 on right side of seam
            full_ramp = cosine_ramp(2 * W)[None, :, None]
            w_left = full_ramp[:, :W, :]   # 0.0 -> 0.5
            w_right = full_ramp[:, W:, :]  # 0.5 -> 1.0

            # Seam P2 -> P3
            p2[:, -W:] = (1.0 - w_left) * p2[:, -W:] + w_left * ctx_p2[:, -W:]
            p3[:, :W] = (1.0 - w_right) * ctx_p3[:, :W] + w_right * p3[:, :W]

            # Seam P4 -> P1 (360 wraparound)
            p4[:, -W:] = (1.0 - w_left) * p4[:, -W:] + w_left * ctx_p4[:, -W:]
            p1[:, :W] = (1.0 - w_right) * ctx_p1[:, :W] + w_right * p1[:, :W]

            panels = [
                (i12["panels"][0], p1),
                (i12["panels"][1], p2),
                (i34["panels"][0], p3),
                (i34["panels"][1], p4),
            ]
            wraps = True
        else:
            raise ValueError(f"Unexpected VR room layout for {vr_name}: {ids}")

        # Measure seam continuity and alignment for each panel
        seam_maes = []
        n = len(panels)
        for idx, (sym, arr) in enumerate(panels):
            next_arr = panels[(idx + 1) % n][1] if (idx + 1 < n or wraps) else None
            if next_arr is not None:
                s_mae = float(np.mean(np.abs(arr[:, -1, :] - next_arr[:, 0, :])))
                seam_maes.append(s_mae)

            # Verify alignment against ROM original active 253x249 region
            orig_path = os.path.join(ROOT, "vr_originals", vr_name, f"{sym}.png")
            orig_full = np.asarray(Image.open(orig_path).convert("RGB"))
            orig_active = orig_full[:249, :253]
            dx, dy, mae0, mae_best = check_alignment(
                orig_active, np.clip(np.round(arr), 0, 255).astype(np.uint8)
            )
            if (dx, dy) != (0, 0):
                shifted.append((f"{vr_name}/{sym}", dx, dy, mae0, mae_best))

            tile_rgba = build_vr_tile_1024(arr, next_arr)
            dest = os.path.join(final_dir, vr_name, f"{sym}.png")
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            tile_rgba.save(dest)

            # Pack OTEX v1: 256x256 Palette8bpp (1 B/px) -> 1024x1024 RGBA32 (4 B/px)
            # hByteScale = (1024/256) * (4/1) = 16.0, vPixelScale = 1024/256 = 4.0
            blob = pack_otex_v1(tile_rgba, h_byte_scale=16.0, v_pixel_scale=4.0)
            verify_otex_v1(blob, 1024, 1024, 16.0, 4.0)
            arc_path = f"alt/textures/{vr_name}/{sym}"
            packed_entries.append((arc_path, blob))

        # Stitched preview strip for this room
        stitched = np.concatenate(
            [np.clip(np.round(a), 0, 255).astype(np.uint8) for _, a in panels], axis=1
        )
        seam_str = ", ".join(f"{m:.1f}" for m in seam_maes)
        print(f"  {vr_name:18s} ({n}p, wrap={str(wraps):5s}) seam_MAEs=[{seam_str}]")
        room_previews.append((f"{vr_name} ({n}p) seams=[{seam_str}]", Image.fromarray(stitched)))

        # Save full-res stitched Market panoramas for close inspection
        if vr_name in ("vr_MDVR_static", "vr_MNVR_static", "vr_RUVR_static", "vr_LHVR_static"):
            Image.fromarray(stitched).save(
                os.path.join(ROOT, "comparisons", f"stitched_{vr_name}.jpg"), quality=93
            )

    make_contact_sheet(
        room_previews,
        cols=2,
        thumb_w=800,
        thumb_h=220,
        out_path=os.path.join(ROOT, "comparisons", "all22_vr_seedvr2_sheet.jpg"),
    )
    print(f"VR summary: {len(packed_entries)}/67 tiles verified, shifted={len(shifted)}")
    if shifted:
        print("  Shifted VR tiles:", shifted)
    return packed_entries


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hybrid", action="store_true", help="Prefer all verified Nano Banana restorations over SeedVR2")
    parser.add_argument(
        "--nb-scenes",
        type=str,
        default="",
        help="Comma-separated scene folder names to use Nano Banana for (everything else uses SeedVR2)",
    )
    parser.add_argument("--out-name", type=str, default="", help="Custom output .o2r filename inside pack/")
    args = parser.parse_args()

    nb_scenes = set(s.strip() for s in args.nb_scenes.split(",") if s.strip()) if args.nb_scenes else None
    fixed_entries, nb_cnt, sv2_cnt = process_fixed(use_nanobanana=args.hybrid, nb_scenes=nb_scenes)
    vr_entries = process_vr()
    all_entries = fixed_entries + vr_entries
    assert len(all_entries) == 102, f"Expected 102 entries, got {len(all_entries)}"

    if args.out_name:
        o2r_name = args.out_name
    elif nb_scenes is not None:
        o2r_name = "z_OoT_HD_Backgrounds_BestOfBoth.o2r"
    elif args.hybrid:
        o2r_name = "z_OoT_HD_Backgrounds_NanoBanana_SeedVR2.o2r"
    else:
        o2r_name = "z_OoT_SeedVR2_HD_Backgrounds.o2r"
    out_o2r = os.path.join(ROOT, "pack", o2r_name)
    os.makedirs(os.path.dirname(out_o2r), exist_ok=True)
    print(f"\n=== Packing {out_o2r} ({len(all_entries)} OTEX v1 entries) ===")
    with zipfile.ZipFile(out_o2r, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for arc_path, blob in all_entries:
            zf.writestr(arc_path, blob)

    # Final archive verification pass
    with zipfile.ZipFile(out_o2r, "r") as zf:
        names = zf.namelist()
        assert len(names) == 102
        bad = zf.testzip()
        assert bad is None, f"Corrupt zip entry: {bad}"
        fixed_cnt = sum(1 for n in names if n.startswith("alt/scenes/shared/"))
        vr_cnt = sum(1 for n in names if n.startswith("alt/textures/vr_"))
        assert fixed_cnt == 35 and vr_cnt == 67

    size_mb = os.path.getsize(out_o2r) / (1024 * 1024)
    print(
        f"SUCCESS: {out_o2r} ({size_mb:.1f} MB, {fixed_cnt} fixed [NB={nb_cnt}, SeedVR2={sv2_cnt}] + {vr_cnt} VR = 102 entries)"
    )


if __name__ == "__main__":
    main()
