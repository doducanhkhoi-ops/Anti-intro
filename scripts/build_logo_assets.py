"""Upscale official Antigravity icon to crisp 1024x1024 SDF-smoothed PNG
and extract exact, jump-free outer/inner arch contour polylines."""

import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "antigravity-logo-256.png"
OUT_PNG = ROOT / "assets" / "antigravity-logo-1024.png"
OUT_MASK = ROOT / "assets" / "antigravity-contour.json"


def smooth_open_curve(pts: np.ndarray, passes: int = 4) -> np.ndarray:
    out = pts.copy().astype(np.float64)
    for _ in range(passes):
        if len(out) > 4:
            out[1:-1] = 0.25 * out[:-2] + 0.5 * out[1:-1] + 0.25 * out[2:]
    return out


def smooth_closed_curve(pts: np.ndarray, window: int = 5) -> np.ndarray:
    pad = window // 2
    ext = np.vstack([pts[-pad:], pts, pts[:pad]])
    kernel = np.ones(window) / window
    x = np.convolve(ext[:, 0], kernel, mode="valid")
    y = np.convolve(ext[:, 1], kernel, mode="valid")
    return np.column_stack([x, y])


def resample_polyline(pts: np.ndarray, n_samples: int = 200) -> np.ndarray:
    diffs = np.diff(pts, axis=0)
    seg = np.hypot(diffs[:, 0], diffs[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    total = cum[-1]
    if total == 0:
        return pts
    targets = np.linspace(0.0, total, n_samples)
    xs = np.interp(targets, cum, pts[:, 0])
    ys = np.interp(targets, cum, pts[:, 1])
    return np.column_stack([xs, ys])


def trace_arch_stroke(alpha_mask: np.ndarray) -> dict:
    """Split strictly at horizontal center mid_x so left & right legs never cross."""
    h, w = alpha_mask.shape
    binary = alpha_mask > 128

    ys_all, xs_all = np.where(binary)
    mid_x = 0.5 * (float(xs_all.min()) + float(xs_all.max()))

    # Split scanlines into apex (single solid span crossing mid_x) vs split legs (left & right separate)
    left_outer, right_outer = [], []
    left_inner, right_inner = [], []
    center_left, center_right = [], []

    for y in range(h):
        cols = np.where(binary[y])[0]
        if len(cols) == 0:
            continue
        left_cols = cols[cols < mid_x]
        right_cols = cols[cols >= mid_x]
        has_gap = len(np.where(np.diff(cols) > 10)[0]) > 0

        if has_gap:
            if len(left_cols):
                left_outer.append((float(left_cols[0]), float(y)))
                left_inner.append((float(left_cols[-1]), float(y)))
                center_left.append((0.5 * (left_cols[0] + left_cols[-1]), float(y)))
            if len(right_cols):
                right_outer.append((float(right_cols[-1]), float(y)))
                right_inner.append((float(right_cols[0]), float(y)))
                center_right.append((0.5 * (right_cols[0] + right_cols[-1]), float(y)))
        else:
            # Check whether this solid row is the apex (spans across mid_x) or a single uneven foot tip
            spans_center = (cols[0] < mid_x - 20) and (cols[-1] > mid_x + 20)
            if spans_center:
                left_outer.append((float(cols[0]), float(y)))
                right_outer.append((float(cols[-1]), float(y)))
            elif cols[-1] < mid_x:
                left_outer.append((float(cols[0]), float(y)))
                left_inner.append((float(cols[-1]), float(y)))
            elif cols[0] > mid_x:
                right_outer.append((float(cols[-1]), float(y)))
                right_inner.append((float(cols[0]), float(y)))

    # Smooth the four half-curves independently BEFORE joining, keeping exact rounded tip wrap
    outer_l = smooth_open_curve(np.array(left_outer[::-1], dtype=np.float64), passes=4)
    outer_r = smooth_open_curve(np.array(right_outer, dtype=np.float64), passes=4)
    inner_l = smooth_open_curve(np.array(left_inner[::-1], dtype=np.float64), passes=4)
    inner_r = smooth_open_curve(np.array(right_inner, dtype=np.float64), passes=4)

    # Insert clean curved inner-arch peak bridge? No, inner_l top & inner_r top are already adjacent!
    outer = np.vstack([outer_l, outer_r])
    inner = np.vstack([inner_l, inner_r])

    # Add true rounded apex cap at very top and rounded foot tips on closed loop (via natural ordering)
    # outer: bottom-left -> apex -> bottom-right
    # inner[::-1]: bottom-right-inner -> inner peak -> bottom-left-inner
    # Verify max segment jump so NO stray horizontal bridge can ever slip in!
    closed = np.vstack([outer, inner[::-1]])
    closed = smooth_closed_curve(closed, window=5)

    # Centerline arch (left foot -> apex -> right foot)
    apex_y = float(min(outer_l[-1, 1], outer_r[0, 1]))
    inner_peak_y = float(min(inner_l[-1, 1], inner_r[0, 1]))
    apex_mid = np.array([[mid_x, 0.52 * apex_y + 0.48 * inner_peak_y]])
    centerline = np.vstack([
        np.array(center_left[::-1], dtype=np.float64),
        apex_mid,
        np.array(center_right, dtype=np.float64),
    ])
    centerline = smooth_open_curve(resample_polyline(centerline, 180), passes=5)

    def max_jump(arr: np.ndarray, close: bool = False) -> float:
        d = np.diff(arr, axis=0)
        jumps = np.hypot(d[:, 0], d[:, 1])
        if close:
            jumps = np.append(jumps, np.hypot(arr[0, 0] - arr[-1, 0], arr[0, 1] - arr[-1, 1]))
        return float(jumps.max())

    print(
        f"max jumps (px @ 1024): outer={max_jump(outer):.1f} "
        f"inner={max_jump(inner):.1f} closed={max_jump(closed, True):.1f}"
    )

    def norm(arr: np.ndarray) -> list:
        return [[round(float(x / w - 0.5), 5), round(float(y / h - 0.5), 5)] for x, y in arr]

    return {
        "outer": norm(resample_polyline(outer, 200)),
        "inner": norm(resample_polyline(inner, 150)),
        "closed": norm(resample_polyline(closed, 340)),
        "centerline": norm(centerline),
    }


def upscale_logo_clean(src_path: Path, size: int = 1024) -> np.ndarray:
    im = Image.open(src_path).convert("RGBA")
    arr = np.array(im).astype(np.float32)

    rgb = arr[:, :, :3].copy()
    alpha = arr[:, :, 3]
    mask = alpha > 40
    rgb_blur = np.array(Image.fromarray(np.uint8(rgb)).filter(ImageFilter.GaussianBlur(radius=6))).astype(np.float32)
    rgb_filled = np.where(mask[:, :, None], rgb, rgb_blur)
    for r in [16, 36]:
        b = np.array(Image.fromarray(np.uint8(rgb_filled)).filter(ImageFilter.GaussianBlur(radius=r))).astype(np.float32)
        rgb_filled = np.where(mask[:, :, None], rgb, b)

    rgb_up_arr = np.array(
        Image.fromarray(np.uint8(np.clip(rgb_filled, 0, 255))).resize((size, size), Image.Resampling.BICUBIC)
    ).astype(np.float32)
    luma = (0.2126 * rgb_up_arr[:, :, 0] + 0.7152 * rgb_up_arr[:, :, 1] + 0.0722 * rgb_up_arr[:, :, 2])[:, :, None]
    rgb_up_arr = np.clip(luma + (rgb_up_arr - luma) * 1.14, 0, 255)

    a_up = Image.fromarray(np.uint8(alpha)).resize((size, size), Image.Resampling.BICUBIC)
    a_smooth = np.array(a_up.filter(ImageFilter.GaussianBlur(radius=2.4))).astype(np.float32) / 255.0
    t = np.clip((a_smooth - 0.455) / (0.545 - 0.455), 0.0, 1.0)
    a_crisp = t * t * (3.0 - 2.0 * t)

    out_rgba = np.dstack([rgb_up_arr, a_crisp * 255.0]).astype(np.uint8)
    Image.fromarray(out_rgba, mode="RGBA").save(OUT_PNG)
    return (a_crisp * 255.0).astype(np.uint8)


def main():
    a_mask = upscale_logo_clean(SRC, 1024)
    contours = trace_arch_stroke(a_mask)
    OUT_MASK.write_text(json.dumps(contours), encoding="utf-8")
    print(f"Saved {OUT_PNG.name} and {OUT_MASK.name}:", {k: len(v) for k, v in contours.items()})


if __name__ == "__main__":
    main()
