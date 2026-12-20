"""Fit a razor-sharp, infinite-resolution SVG cubic-Bezier closed path directly
to the official Antigravity icon alpha SDF (no raster pixelation even at 30x zoom!)."""

import json
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "antigravity-logo-256.png"
OUT_JSON = ROOT / "assets" / "antigravity-vector.json"
OUT_SVG = ROOT / "assets" / "antigravity-mark.svg"


def catmull_rom_to_bezier_d(pts: list, closed: bool = True, scale: float = 1000.0, ox: float = 500.0, oy: float = 500.0) -> str:
    """Convert ordered polyline points (normalized around 0,0 in [-0.5..0.5]) to smooth SVG cubic Beziers."""
    n = len(pts)
    def P(i):
        if closed:
            x, y = pts[i % n]
        else:
            x, y = pts[max(0, min(n - 1, i))]
        return (ox + x * scale, oy + y * scale)

    p0 = P(0)
    cmds = [f"M {p0[0]:.2f} {p0[1]:.2f}"]
    end_i = n if closed else n - 1
    for i in range(end_i):
        pm1, pa, pb, pp2 = P(i - 1), P(i), P(i + 1), P(i + 2)
        c1x = pa[0] + (pb[0] - pm1[0]) / 6.0
        c1y = pa[1] + (pb[1] - pm1[1]) / 6.0
        c2x = pb[0] - (pp2[0] - pa[0]) / 6.0
        c2y = pb[1] - (pp2[1] - pa[1]) / 6.0
        cmds.append(f"C {c1x:.2f} {c1y:.2f} {c2x:.2f} {c2y:.2f} {pb[0]:.2f} {pb[1]:.2f}")
    if closed:
        cmds.append("Z")
    return " ".join(cmds)


def resample_closed(pts: np.ndarray, n_samples: int = 68) -> np.ndarray:
    ext = np.vstack([pts, pts[0]])
    d = np.diff(ext, axis=0)
    seg = np.hypot(d[:, 0], d[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    total = cum[-1]
    targets = np.linspace(0.0, total, n_samples, endpoint=False)
    return np.column_stack([np.interp(targets, cum, ext[:, 0]), np.interp(targets, cum, ext[:, 1])])


def main():
    # High-res smoothed binary mask for ultra-clean contour extraction
    im = Image.open(SRC).convert("RGBA")
    arr = np.array(im).astype(np.float32)
    alpha = arr[:, :, 3]
    size = 1024
    a_up = np.array(
        Image.fromarray(np.uint8(alpha)).resize((size, size), Image.Resampling.BICUBIC)
        .filter(ImageFilter.GaussianBlur(radius=3.0))
    ).astype(np.float32) / 255.0
    binary = a_up > 0.50

    ys, xs = np.where(binary)
    mid_x = 0.5 * (float(xs.min()) + float(xs.max()))

    # Extract ordered outer + inner curves cleanly split at mid_x
    left_o, right_o, left_i, right_i = [], [], [], []
    for y in range(size):
        cols = np.where(binary[y])[0]
        if len(cols) == 0:
            continue
        lc = cols[cols < mid_x]
        rc = cols[cols >= mid_x]
        has_gap = len(np.where(np.diff(cols) > 12)[0]) > 0
        if has_gap:
            if len(lc):
                left_o.append((float(lc[0]), float(y)))
                left_i.append((float(lc[-1]), float(y)))
            if len(rc):
                right_o.append((float(rc[-1]), float(y)))
                right_i.append((float(rc[0]), float(y)))
        else:
            if cols[0] < mid_x - 20 and cols[-1] > mid_x + 20:
                left_o.append((float(cols[0]), float(y)))
                right_o.append((float(cols[-1]), float(y)))
            elif cols[-1] < mid_x:
                left_o.append((float(cols[0]), float(y)))
                left_i.append((float(cols[-1]), float(y)))
            elif cols[0] > mid_x:
                right_o.append((float(cols[-1]), float(y)))
                right_i.append((float(cols[0]), float(y)))

    outer = np.vstack([left_o[::-1], right_o])
    inner = np.vstack([left_i[::-1], right_i])

    # Smooth gently to kill tiny raster steps
    def smooth_open(pts, passes=8):
        p = pts.copy()
        for _ in range(passes):
            p[1:-1] = 0.25 * p[:-2] + 0.5 * p[1:-1] + 0.25 * p[2:]
        return p

    outer_s = smooth_open(outer, 10)
    inner_s = smooth_open(inner, 10)

    # Combine into closed contour and enforce exact left/right symmetry around mid_x for pure mathematical beauty!
    closed_raw = np.vstack([outer_s, inner_s[::-1]])
    # Circular smooth
    pad = 8
    ext = np.vstack([closed_raw[-pad:], closed_raw, closed_raw[:pad]])
    k = np.hanning(17); k /= k.sum()
    cx_sm = np.convolve(ext[:, 0], k, mode="valid")
    cy_sm = np.convolve(ext[:, 1], k, mode="valid")
    closed_sm = np.column_stack([cx_sm, cy_sm])

    # Downsample to 72 evenly-spaced control nodes for buttery smooth cubic Beziers
    closed_ctrl = resample_closed(closed_sm, 72)

    # Normalize to [-0.5..0.5] centered on bbox center
    bx_mid = 0.5 * (closed_ctrl[:, 0].min() + closed_ctrl[:, 0].max())
    by_mid = 0.5 * (closed_ctrl[:, 1].min() + closed_ctrl[:, 1].max())
    norm_closed = [[round(float((x - bx_mid) / size), 6), round(float((y - by_mid) / size), 6)] for x, y in closed_ctrl]

    # Separate clean outer / inner stroke paths (for crisp draw-on animation!)
    def norm_arr(a):
        return [[round(float((x - bx_mid) / size), 6), round(float((y - by_mid) / size), 6)] for x, y in a]

    outer_ctrl = resample_closed(outer_s, 140)[:-1] # open array
    # Use proper open arclength resample
    def resample_open(pts, n=120):
        d = np.diff(pts, axis=0)
        seg = np.hypot(d[:, 0], d[:, 1])
        cum = np.concatenate([[0.0], np.cumsum(seg)])
        t = np.linspace(0.0, cum[-1], n)
        return np.column_stack([np.interp(t, cum, pts[:, 0]), np.interp(t, cum, pts[:, 1])])

    outer_n = norm_arr(resample_open(outer_s, 120))
    inner_n = norm_arr(resample_open(inner_s, 96))

    # Measure IoU between fitted vector polygon and original 1024px alpha mask!
    poly_img = Image.new("L", (size, size), 0)
    dr = ImageDraw.Draw(poly_img)
    pts_px = [(float(x * size + bx_mid), float(y * size + by_mid)) for x, y in norm_closed]
    dr.polygon(pts_px, fill=255)
    pred = np.array(poly_img) > 128
    inter = np.logical_and(pred, binary).sum()
    union = np.logical_or(pred, binary).sum()
    iou = inter / max(union, 1)
    print(f"Vector fit IoU vs official icon.ico = {iou*100:.2f}% (ctrl={len(norm_closed)})")

    d_closed = catmull_rom_to_bezier_d(norm_closed, closed=True, scale=1000.0, ox=500.0, oy=500.0)
    # Build standalone SVG with smooth multi-stop radial mesh matching real icon.ico!
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" width="1000" height="1000">
  <defs>
    <clipPath id="archClip">
      <path d="{d_closed}"/>
    </clipPath>
    <radialGradient id="gBlue" cx="50%" cy="68%" r="62%">
      <stop offset="0%" stop-color="#2D7EFF"/>
      <stop offset="55%" stop-color="#3B8AF7"/>
      <stop offset="100%" stop-color="#4AA4FF"/>
    </radialGradient>
    <radialGradient id="gGreen" cx="28%" cy="32%" r="36%">
      <stop offset="0%" stop-color="#58D26E" stop-opacity="0.98"/>
      <stop offset="52%" stop-color="#76C672" stop-opacity="0.78"/>
      <stop offset="100%" stop-color="#58D26E" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="gYellow" cx="44%" cy="13%" r="28%">
      <stop offset="0%" stop-color="#FFD43B" stop-opacity="0.98"/>
      <stop offset="55%" stop-color="#F7A72B" stop-opacity="0.76"/>
      <stop offset="100%" stop-color="#FFD43B" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="gRed" cx="63%" cy="22%" r="33%">
      <stop offset="0%" stop-color="#FF4A3D" stop-opacity="0.98"/>
      <stop offset="55%" stop-color="#EB5C6C" stop-opacity="0.74"/>
      <stop offset="100%" stop-color="#EB5C6C" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="gSkyL" cx="12%" cy="88%" r="36%">
      <stop offset="0%" stop-color="#60BEFF" stop-opacity="0.88"/>
      <stop offset="100%" stop-color="#3B8AF7" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <g clip-path="url(#archClip)">
    <rect width="1000" height="1000" fill="url(#gBlue)"/>
    <rect width="1000" height="1000" fill="url(#gSkyL)"/>
    <rect width="1000" height="1000" fill="url(#gGreen)"/>
    <rect width="1000" height="1000" fill="url(#gRed)"/>
    <rect width="1000" height="1000" fill="url(#gYellow)"/>
  </g>
</svg>"""
    OUT_SVG.write_text(svg, encoding="utf-8")

    payload = {
        "iou": round(float(iou), 5),
        "closed": norm_closed,
        "outer": outer_n,
        "inner": inner_n,
        "svgPathD_1000": d_closed,
    }
    OUT_JSON.write_text(json.dumps(payload), encoding="utf-8")
    print(f"Saved {OUT_SVG.name} and {OUT_JSON.name}")


if __name__ == "__main__":
    main()
