"""Generate the rainy-window artwork used by the welcome screen.

Outputs (in ../图片):
  * 雨窗背景.png                  – complete rain-on-glass background, no butterflies
  * 雨窗背景_蝴蝶.png             – the same background with ghost butterflies
  * 雨面水滴纹理_透明叠加.png     – transparent rain / condensation foreground
  * 蝴蝶_半透明灰度.png           – one neutral-grey, semi-transparent butterfly
  * 蝴蝶群_透明叠加.png           – the butterfly group placed for the composite

The butterflies are cut from the public-domain mimicry plate by R. C. Punnett
(1915, Biodiversity Heritage Library, via Wikimedia Commons) and turned into
soft, neutral-grey ghosts.  The rain, mist and foliage scene is generated
procedurally with numpy/Pillow.

Run with:  python scripts/build_assets.py            (full resolution)
           python scripts/build_assets.py --preview  (half-size quick look)
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "图片"
WORK_DIR = ROOT / "ref"

FULL_W, FULL_H = 2437, 1308


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def blur_f(arr: np.ndarray, radius: float) -> np.ndarray:
    """Gaussian blur for float arrays (Pillow filters do not accept mode F)."""
    if radius <= 0:
        return arr.astype(np.float32, copy=False)
    a = np.asarray(arr, dtype=np.float32)
    pad = int(math.ceil(3.0 * radius))
    pad = max(0, min(pad, a.shape[0] - 1, a.shape[1] - 1))
    if pad:
        a = np.pad(a, ((pad, pad), (pad, pad)), mode="reflect")
    hh, ww = a.shape
    fy = np.fft.fftfreq(hh).astype(np.float32)[:, None]
    fx = np.fft.rfftfreq(ww).astype(np.float32)[None, :]
    kernel = np.exp(-2.0 * (math.pi ** 2) * (radius ** 2) * (fx * fx + fy * fy))
    res = np.fft.irfft2(np.fft.rfft2(a) * kernel, s=a.shape).astype(np.float32)
    if pad:
        res = res[pad:-pad, pad:-pad]
    return res


def ensure_rgb(arr: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGB")


def palette_map(value: np.ndarray, stops, colors) -> np.ndarray:
    stops = np.asarray(stops, dtype=np.float32)
    colors = np.asarray(colors, dtype=np.float32) / 255.0
    return np.stack([np.interp(value, stops, colors[:, c]) for c in range(3)], axis=-1)


def noise_field(rng, low_w: int, low_h: int, w: int, h: int, sigma_low: float = 0.0) -> np.ndarray:
    a = rng.standard_normal((low_h, low_w)).astype(np.float32)
    if sigma_low > 0:
        a = blur_f(a, sigma_low)
    im = Image.fromarray(a, mode="F").resize((w, h), Image.Resampling.BICUBIC)
    out = np.array(im, dtype=np.float32, copy=True)
    out -= out.mean()
    out /= out.std() + 1e-6
    return out


def vertical_noise(rng, nx: int, ny: int, w: int, h: int) -> np.ndarray:
    """More variation across x than y -> soft vertical streaks."""
    return noise_field(rng, nx, ny, w, h)


# ---------------------------------------------------------------------------
# blurred outdoor scene (everything that is behind the glass)
# ---------------------------------------------------------------------------
def build_scene(w: int, h: int, seed: int = 20261223) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    x = xx / max(1, w - 1)
    y = yy / max(1, h - 1)

    def gauss(cx, cy, sx, sy):
        return np.exp(-0.5 * (((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2))

    # --- misty light behind the glass -------------------------------------
    lum = np.full((h, w), 0.500, dtype=np.float32)
    lum += 0.400 * gauss(0.550, 0.18, 0.270, 0.320)
    lum += 0.145 * gauss(0.550, 0.55, 0.160, 0.390)
    lum += 0.060 * gauss(0.550, 0.015, 0.340, 0.075)
    lum += 0.060 * gauss(0.500, 0.08, 0.550, 0.200)
    lum += 0.055 * gauss(0.300, 0.40, 0.220, 0.340)
    # soft light leaking in around the dark trees at both sides
    lum += 0.040 * gauss(0.06, 0.36, 0.20, 0.55)
    lum += 0.035 * gauss(0.94, 0.36, 0.20, 0.55)

    # darker sides / bottom, like tree lines and a deep window reveal
    lum -= 0.020 * (1.0 - smoothstep(0.0, 0.215, x))
    lum -= 0.030 * smoothstep(0.785, 1.0, x)
    lum -= 0.130 * smoothstep(0.77, 1.06, y)
    lum -= 0.060 * smoothstep(0.50, 1.00, y)
    lum -= 0.030 * gauss(0.015, 0.95, 0.16, 0.20)
    lum -= 0.030 * gauss(0.99, 0.93, 0.16, 0.22)

    # clouds of light / damp patches
    lum += 0.032 * noise_field(rng, 7, 5, w, h)
    lum += 0.026 * noise_field(rng, 15, 8, w, h)

    # blurred trunks and branches, mostly in the outer thirds
    tree_mask = np.zeros((h, w), dtype=np.float32)
    trunks = [
        (0.070, 0.026, 0.34, 0.2, 0.0),
        (0.135, 0.016, 0.23, 1.8, 0.3),
        (0.205, 0.021, 0.27, 3.4, 0.1),
        (0.285, 0.012, 0.16, 5.1, 0.2),
        (0.355, 0.018, 0.18, 2.6, 0.15),
        (0.690, 0.011, 0.10, 4.2, 0.1),
        (0.755, 0.018, 0.18, 0.9, 0.2),
        (0.825, 0.024, 0.33, 2.1, 0.15),
        (0.902, 0.022, 0.34, 4.6, 0.2),
        (0.958, 0.014, 0.24, 5.4, 0.1),
    ]
    for cx, sw, amp, phase, drift in trunks:
        wobble = 0.006 * np.sin(y * 7.0 + phase) + drift * (y - 0.5)
        band = np.exp(-0.5 * ((x - cx - wobble) / sw) ** 2)
        # irregular vertical extent, softer toward the bottom
        ymod = 0.42 + 0.58 * (0.5 + 0.5 * np.sin(y * 8.0 + phase * 1.7))
        ymod *= 1.0 - 0.55 * smoothstep(0.72, 1.0, y)
        tree_mask += amp * band * ymod
    tree_mask = blur_f(tree_mask, 0.010 * w)
    lum -= 1.25 * tree_mask

    # out-of-focus branches and leaf masses; this is what makes the scene read
    # as a wet window looking into a garden rather than a plain gradient
    q = 4
    fw, fh = max(64, w // q), max(64, h // q)
    canopy = Image.new("L", (fw, fh), 0)
    cd = ImageDraw.Draw(canopy)

    def leaf_patch(x0, x1, y0, y1, count, strength=(55, 150)):
        for _ in range(count):
            px = rng.uniform(x0, x1) * fw
            py = rng.uniform(y0, y1) * fh
            rx = rng.uniform(0.020, 0.085) * fw
            ry = rng.uniform(0.035, 0.140) * fh
            cd.ellipse((px - rx, py - ry, px + rx, py + ry),
                       fill=int(rng.uniform(*strength)))

    leaf_patch(0.00, 0.24, 0.00, 0.34, 26)
    leaf_patch(0.76, 1.00, 0.00, 0.34, 22)
    leaf_patch(0.00, 0.22, 0.30, 0.78, 20, (45, 130))
    leaf_patch(0.79, 1.00, 0.34, 0.80, 18, (45, 130))
    leaf_patch(0.00, 1.00, 0.84, 1.00, 42, (50, 140))
    leaf_patch(0.25, 0.44, 0.30, 0.92, 10, (30, 95))
    leaf_patch(0.62, 0.79, 0.30, 0.92, 10, (30, 95))

    # soft branches reaching into the frame from the trunks
    for cx, sw, amp, phase, drift in trunks:
        for _ in range(2):
            side = 1.0 if cx < 0.5 else -1.0
            y0 = rng.uniform(0.06, 0.72) * fh
            length = rng.uniform(0.035, 0.13) * fw
            slope = rng.uniform(-0.55, 0.55)
            x0 = cx * fw
            pts = []
            for t in (0.0, 0.35, 0.70, 1.0):
                pts.append((x0 + side * length * t, y0 + slope * length * t + rng.uniform(-0.008, 0.008) * fh))
            width = int(rng.uniform(1.0, 3.4))
            cd.line(pts, fill=int(rng.uniform(70, 150)), width=width, joint="curve")
            # a little foliage cluster at the end of the branch
            ex, ey = pts[-1]
            rx = rng.uniform(0.028, 0.075) * fw
            ry = rng.uniform(0.040, 0.095) * fh
            cd.ellipse((ex - rx, ey - ry, ex + rx, ey + ry),
                       fill=int(rng.uniform(55, 125)))

    canopy_arr = np.asarray(canopy.resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    canopy_arr = blur_f(canopy_arr, 0.015 * w)
    lum -= 0.20 * canopy_arr

    # low-hanging dark canopy in the top corners and bottom edge
    lum -= 0.10 * gauss(0.04, 0.03, 0.16, 0.11)
    lum -= 0.08 * gauss(0.97, 0.02, 0.14, 0.11)
    lum -= 0.055 * gauss(0.50, 1.04, 0.48, 0.10)

    # soft vertical light and shade seen through the running water
    edge_weight = 0.40 + 0.60 * (1.0 - np.exp(-((x - 0.550) / 0.30) ** 2))
    lum += (0.026 * vertical_noise(rng, 82, 3, w, h)
            + 0.014 * vertical_noise(rng, 210, 5, w, h)) * edge_weight
    lum += 0.050 * vertical_noise(rng, 14, 2, w, h) * gauss(0.58, 0.42, 0.30, 0.46)

    # distant bokeh lights, kept very quiet
    bokeh = np.zeros((h, w), dtype=np.float32)
    for _ in range(24):
        cx = rng.uniform(0.28, 0.82)
        cy = rng.uniform(0.04, 0.66)
        radius = rng.uniform(0.004, 0.018) * w
        amp = rng.uniform(0.012, 0.055)
        d = np.sqrt((xx - cx * w) ** 2 + (yy - cy * h) ** 2) / radius
        disk = (1.0 - smoothstep(0.70, 1.02, d)) * (0.75 + 0.25 * smoothstep(0.55, 0.95, d))
        bokeh += amp * disk
    lum += bokeh

    lum = np.where(lum > 0.82, 0.82 + 0.14 * np.tanh((lum - 0.82) / 0.14), lum)
    lum = np.clip(lum, 0.0, 1.0)

    # blue-steel palette
    stops = [0.0, 0.16, 0.32, 0.48, 0.64, 0.80, 0.93, 1.0]
    colors = [
        (10, 22, 46),
        (22, 42, 77),
        (39, 66, 112),
        (62, 94, 146),
        (95, 126, 180),
        (134, 162, 213),
        (179, 201, 241),
        (223, 236, 252),
    ]
    rgb = palette_map(lum, stops, colors)

    # a cool drifting mist, slightly frosted
    mist_noise = np.clip(0.5 + 0.5 * noise_field(rng, 10, 7, w, h), 0.0, 1.0)
    mist_strength = 0.10 + 0.24 * gauss(0.550, 0.24, 0.26, 0.30)
    mist_strength = np.clip(mist_strength * (0.55 + 0.45 * mist_noise), 0.0, 0.36)
    fog_color = np.array([0.69, 0.78, 0.92], dtype=np.float32)
    rgb = rgb * (1.0 - mist_strength[..., None]) + fog_color * mist_strength[..., None]

    # frost / dusty condensation, strongest in the dark corners
    edge_factor = np.clip((1.0 - smoothstep(0.0, 0.24, x)) + smoothstep(0.76, 1.0, x)
                          + smoothstep(0.80, 1.04, y), 0.0, 1.0)
    frost_noise = np.clip(0.5 + 0.5 * noise_field(rng, 160, 90, w, h), 0.0, 1.0)
    frost_alpha = 0.08 * edge_factor * (0.35 + 0.65 * frost_noise)
    rgb = rgb * (1.0 - frost_alpha[..., None]) + fog_color * 0.82 * frost_alpha[..., None]

    # gentle vignette
    vignette = 1.0 - 0.09 * smoothstep(0.48, 0.96, np.sqrt(((x - 0.57) / 0.72) ** 2 + ((y - 0.50) / 0.78) ** 2))
    rgb *= vignette[..., None]
    rgb = np.clip(rgb, 0.0, 1.0)

    return rgb, lum


# ---------------------------------------------------------------------------
# droplets
# ---------------------------------------------------------------------------
def _over(bottom: np.ndarray, top: np.ndarray) -> np.ndarray:
    """Straight-alpha 'over' for float arrays HxWx4."""
    ba = bottom[..., 3:4]
    ta = top[..., 3:4]
    oa = ta + ba * (1.0 - ta)
    out_rgb = (top[..., :3] * ta + bottom[..., :3] * ba * (1.0 - ta)) / np.clip(oa, 1e-6, None)
    return np.concatenate([out_rgb, oa], axis=-1)


def _layer(color, alpha) -> np.ndarray:
    if isinstance(color, tuple):
        col = np.empty(alpha.shape + (3,), dtype=np.float32)
        col[..., 0], col[..., 1], col[..., 2] = color
    else:
        col = np.broadcast_to(color, alpha.shape + (3,)).astype(np.float32)
    return np.concatenate([col, alpha[..., None]], axis=-1)


def drop_sprite(r: float, variant: int = 0, rng: np.random.Generator | None = None,
                final_size: bool = True) -> Image.Image:
    """A semi-transparent glass bead.  ``r`` is in final-canvas pixels."""
    if rng is None:
        rng = np.random.default_rng(1234 + variant)
    # work at 2x for lazy anti-aliasing; callers draw on a 2x canvas
    rr = r * 2.0
    pad = max(2.0, 0.55 * rr)
    n = int(math.ceil((rr + pad) * 2.0)) + 2
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    c = (n - 1) / 2.0
    dx = (xx - c) / rr
    dy = (yy - c) / rr
    dist = np.sqrt(dx * dx + dy * dy)

    light = np.array([0.81, 0.89, 0.98], dtype=np.float32)
    mid = np.array([0.43, 0.58, 0.78], dtype=np.float32)
    dark = np.array([0.08, 0.17, 0.31], dtype=np.float32)
    white = np.array([0.97, 0.99, 1.0], dtype=np.float32)

    v = 0.88 + 0.08 * (variant % 3)

    # soft shadow outside, falling to the lower right
    sd = np.sqrt((dx - 0.11) ** 2 + (dy - 0.16) ** 2)
    shadow_a = 0.20 * (1.0 - smoothstep(0.84, 1.32, sd)) * smoothstep(0.75, 1.0, dist)
    shadow = _layer(dark * 0.62, shadow_a.astype(np.float32))

    # anti-aliased disk
    inside = 1.0 - smoothstep(0.965, 1.015, dist)
    # slightly more transparent in the middle: the background shows through
    center_glow = np.exp(-0.5 * (((dx + 0.15) / 0.70) ** 2 + ((dy + 0.18) / 0.70) ** 2))
    # very light glass body; the background must stay visible through it
    body_alpha = inside * (0.095 + 0.075 * center_glow + 0.050 * smoothstep(-0.1, 0.95, dy)) * v
    gw = np.clip(0.35 + 0.45 * center_glow, 0.0, 1.0)
    body_col = mid[None, None, :] * (1.0 - gw[..., None]) + light[None, None, :] * gw[..., None]
    body = _layer(body_col.astype(np.float32), body_alpha.astype(np.float32))

    # cool, slightly darker refraction at the bottom of the bead
    bottom_tint = inside * smoothstep(-0.05, 0.95, dy)
    bottom_layer = _layer(dark, (bottom_tint * 0.075 * v).astype(np.float32))

    # dark refracted rim, carried by the lower-right side
    rim = inside * np.exp(-0.5 * ((dist - 0.95) / 0.055) ** 2)
    rim *= 0.08 + 0.27 * smoothstep(-0.20, 0.85, dy) + 0.07 * smoothstep(0.10, 0.85, dx)
    rim_layer = _layer(dark, (rim * 0.48 * v).astype(np.float32))

    # bright crescent on the lower inside edge
    crescent = inside * np.exp(-0.5 * (((dist - 0.81) / 0.070) ** 2)) * np.clip((dy - 0.13) / 0.62, 0.0, 1.0)
    crescent += 0.25 * inside * np.exp(-0.5 * (((dist - 0.82) / 0.06) ** 2)) * np.clip((-dx - 0.55) / 0.4, 0.0, 1.0)
    crescent_layer = _layer(light, np.clip(crescent * 0.27 * v, 0.0, 1.0).astype(np.float32))

    # highlight on the upper-left rim
    ang = np.arctan2(dy, dx)
    hl_dir = -2.25
    ang_diff = np.abs(np.angle(np.exp(1j * (ang - hl_dir))))
    hl_rim = inside * np.exp(-0.5 * ((dist - 0.88) / 0.055) ** 2) * np.exp(-0.5 * (ang_diff / 0.42) ** 2)
    hl_rim_layer = _layer(white, np.clip(hl_rim * 0.48 * v, 0.0, 1.0).astype(np.float32))

    # pinpoint specular (keep a minimum physical size so micro droplets still read)
    sx, sy = -0.30 - 0.03 * (variant % 3), -0.36
    spec_sx = max(0.115, 0.50 / rr)
    spec_sy = max(0.140, 0.58 / rr)
    spec = np.exp(-0.5 * (((dx - sx) / spec_sx) ** 2 + ((dy - sy) / spec_sy) ** 2))
    spec *= inside * (0.88 * v)
    spec_layer = _layer(white, np.clip(spec, 0.0, 0.96).astype(np.float32))

    # tiny secondary highlight
    spec2_sx = max(0.062, 0.38 / rr)
    spec2_sy = max(0.072, 0.44 / rr)
    spec2 = np.exp(-0.5 * (((dx + 0.07) / spec2_sx) ** 2 + ((dy + 0.51) / spec2_sy) ** 2)) * inside * 0.22 * v
    spec2_layer = _layer(white, np.clip(spec2, 0.0, 1.0).astype(np.float32))

    rgba = shadow
    for layer in (body, bottom_layer, rim_layer, crescent_layer, hl_rim_layer, spec_layer, spec2_layer):
        rgba = _over(rgba, layer)

    # downsample by 2 (the overlay is built at 2x)
    arr = np.clip(rgba * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def paste_centered(canvas: Image.Image, sprite: Image.Image, cx: float, cy: float) -> None:
    """Alpha-composite sprite centre onto an RGBA canvas, clipping at edges."""
    sw, sh = sprite.size
    x0 = int(round(cx - sw / 2.0))
    y0 = int(round(cy - sh / 2.0))
    # clip to canvas
    sx0 = max(0, -x0)
    sy0 = max(0, -y0)
    sx1 = min(sw, canvas.width - x0)
    sy1 = min(sh, canvas.height - y0)
    if sx1 <= sx0 or sy1 <= sy0:
        return
    if (sx0, sy0, sx1, sy1) != (0, 0, sw, sh):
        sprite = sprite.crop((sx0, sy0, sx1, sy1))
    canvas.alpha_composite(sprite, (x0 + sx0, y0 + sy0))


DESIGN_RADII = [0.55, 0.75, 1.0, 1.35, 1.8, 2.4, 3.1, 4.0, 5.0, 6.2, 7.7, 9.5,
                11.8, 14.5, 17.8, 21.5, 26.0]


def make_sprite_cache(scale: float = 1.0, seed: int = 771) -> dict[float, list[Image.Image]]:
    """Sprites keyed by their design (full-resolution) radius, sized for this canvas."""
    cache: dict[float, list[Image.Image]] = {}
    for r in DESIGN_RADII:
        actual = r * scale
        cache[r] = [drop_sprite(actual, variant=k, rng=np.random.default_rng(seed + int(r * 100) + k * 17))
                    for k in range(3)]
    return cache


def nearest_radius(radii: list[float], value: float) -> float:
    return min(radii, key=lambda r: abs(r - value))


# ---------------------------------------------------------------------------
# rain foreground
# ---------------------------------------------------------------------------
def build_rain_overlay(w: int, h: int, seed: int = 9001) -> Image.Image:
    rng = np.random.default_rng(seed)
    sc = w / FULL_W              # 1.0 for final artwork, 0.5 for the quick preview
    area_sc = sc * sc
    S = 2                        # build the foreground at 2x and downsample
    ww, hh = w * S, h * S
    ls = S * sc                  # design pixel -> overlay pixel
    overlay = Image.new("RGBA", (ww, hh), (0, 0, 0, 0))

    # ---- vertical runs / rivulets ---------------------------------------
    shadow_mask = Image.new("L", (ww, hh), 0)
    light_mask = Image.new("L", (ww, hh), 0)
    spec_mask = Image.new("L", (ww, hh), 0)
    ds = ImageDraw.Draw(shadow_mask)
    dl = ImageDraw.Draw(light_mask)
    dp = ImageDraw.Draw(spec_mask)

    def wavy_path(x0, y0, length, drift, amp, wavelength, phase, step=None):
        if step is None:
            step = max(2.0, 5.0 * sc)
        pts = []
        n = max(2, int(length / step))
        for i in range(n + 1):
            dy = i * step
            xx = (x0 + drift * dy + amp * math.sin(dy / wavelength + phase)
                  + 0.28 * amp * math.sin(dy / (wavelength * 0.37) + phase * 2.3))
            pts.append((xx, y0 + dy))
        return pts

    n_long = max(7, int(round(28 * sc)))
    n_short = max(18, int(round(80 * sc)))
    run_specs = []
    # long trails: x-drift is a slope (pixels sideways per pixel down)
    for _ in range(n_long):
        x0 = rng.uniform(0.03, 0.97) * ww
        y0 = rng.uniform(-0.10, 0.30) * hh
        length = rng.uniform(0.22, 0.82) * hh
        width = rng.uniform(0.65, 2.2) * ls
        drift = rng.uniform(-0.020, 0.020)
        amp = rng.uniform(0.0005, 0.008) * ww
        wavelength = rng.uniform(0.08, 0.22) * hh
        phase = rng.uniform(0, math.tau)
        run_specs.append((x0, y0, length, width, drift, amp, wavelength, phase, rng.uniform(0.45, 0.95)))
    # fine short streaks
    for _ in range(n_short):
        x0 = rng.uniform(0.02, 0.98) * ww
        y0 = rng.uniform(-0.05, 0.82) * hh
        length = rng.uniform(0.035, 0.22) * hh
        width = rng.uniform(0.40, 1.05) * ls
        drift = rng.uniform(-0.008, 0.008)
        amp = rng.uniform(0.0, 0.003) * ww
        wavelength = rng.uniform(0.05, 0.15) * hh
        phase = rng.uniform(0, math.tau)
        run_specs.append((x0, y0, length, width, drift, amp, wavelength, phase, rng.uniform(0.22, 0.56)))

    for (x0, y0, length, width, drift, amp, wavelength, phase, strength) in run_specs:
        pts = wavy_path(x0, y0, length, drift, amp, wavelength, phase)
        # occasionally break a trail into two pieces
        if rng.random() < 0.20 and len(pts) > 30:
            cut0 = int(len(pts) * rng.uniform(0.25, 0.45))
            cut1 = min(len(pts) - 4, cut0 + int(len(pts) * rng.uniform(0.05, 0.12)))
            parts = [pts[:cut0], pts[cut1:]]
        else:
            parts = [pts]
        for part in parts:
            if len(part) < 2:
                continue
            ds.line(part, fill=int(255 * 0.34 * strength),
                    width=max(2, int(round(width + 1.5 * ls))), joint="curve")
            dl.line([(px - 0.35 * ls, py) for px, py in part], fill=int(255 * 0.38 * strength),
                    width=max(1, int(round(max(0.55, width - 0.2 * ls)))), joint="curve")
            dp.line([(px - 0.65 * ls, py) for px, py in part], fill=int(255 * 0.40 * strength),
                    width=max(1, int(round(max(0.35, width * 0.32)))), joint="curve")

    # soften the masks (in 2x space) and lay them over the transparent sheet
    shadow_mask = shadow_mask.filter(ImageFilter.GaussianBlur(radius=2.2 * ls))
    light_mask = light_mask.filter(ImageFilter.GaussianBlur(radius=0.75 * ls))
    spec_mask = spec_mask.filter(ImageFilter.GaussianBlur(radius=0.35 * ls))

    def mask_layer(mask, color, opacity):
        a = np.asarray(mask, dtype=np.float32) / 255.0 * opacity
        out = np.empty((hh, ww, 4), dtype=np.float32)
        out[..., 0], out[..., 1], out[..., 2] = color
        out[..., 3] = a
        return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")

    overlay = Image.alpha_composite(overlay, mask_layer(shadow_mask, (0.035, 0.095, 0.18), 0.62))
    overlay = Image.alpha_composite(overlay, mask_layer(light_mask, (0.66, 0.78, 0.93), 0.58))
    overlay = Image.alpha_composite(overlay, mask_layer(spec_mask, (0.90, 0.95, 1.0), 0.68))

    # ---- droplets --------------------------------------------------------
    cache = make_sprite_cache(scale=sc)
    radii = sorted(cache)
    placed_big: list[tuple[float, float, float]] = []

    density_field = noise_field(rng, 18, 11, w, h)
    density_field = np.clip(0.5 + 0.5 * density_field / 1.6, 0.0, 1.0)
    # weights: more condensation toward the dark corners and lower edge
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx0, ny0 = xx / w, yy / h
    edge = np.clip((1 - smoothstep(0.0, 0.30, nx0)) + smoothstep(0.70, 1.0, nx0)
                   + 0.70 * smoothstep(0.62, 1.0, ny0), 0.0, 1.6)
    density = 0.38 + 0.42 * density_field + 0.22 * edge

    def pick_position(margin=0.0):
        for _ in range(60):
            px = rng.uniform(margin, 1 - margin)
            py = rng.uniform(margin, 1 - margin)
            if rng.random() < 0.36 or density[int(py * (h - 1)), int(px * (w - 1))] > rng.uniform(0.25, 1.15):
                return px * w, py * h
        return rng.uniform(0, 1) * w, rng.uniform(0, 1) * h

    micro = [0.55, 0.75, 1.0, 1.35, 1.8]
    # micro droplets all over
    for _ in range(int(round(9000 * area_sc))):
        cx, cy = pick_position(0.01)
        target = rng.choice(micro, p=[0.20, 0.29, 0.27, 0.16, 0.08])
        sp = cache[nearest_radius(radii, float(target))][rng.integers(0, 3)]
        paste_centered(overlay, sp, cx * S, cy * S)
    # condensation clusters
    for _ in range(int(round(300 * area_sc))):
        cx, cy = pick_position(0.02)
        spread = rng.uniform(0.012, 0.085) * w
        count = int(rng.integers(7, 35))
        for _ in range(count):
            ang = rng.uniform(0, math.tau)
            rad = abs(rng.normal(0, 0.48)) * spread
            px = cx + math.cos(ang) * rad
            py = cy + math.sin(ang) * rad
            if not (0 <= px < w and 0 <= py < h):
                continue
            target = float(rng.choice([0.55, 0.75, 1.0, 1.35, 1.8, 2.4], p=[0.18, 0.26, 0.26, 0.18, 0.09, 0.03]))
            paste_centered(overlay, cache[nearest_radius(radii, target)][rng.integers(0, 3)], px * S, py * S)

    # small droplets all over
    for _ in range(int(round(2600 * area_sc))):
        px, py = pick_position(0.008)
        target = float(rng.choice([1.8, 2.4, 3.1, 4.0, 5.0, 6.2], p=[0.20, 0.24, 0.22, 0.16, 0.11, 0.07]))
        paste_centered(overlay, cache[nearest_radius(radii, target)][rng.integers(0, 3)], px * S, py * S)
    # medium droplets
    for _ in range(int(round(380 * area_sc))):
        px, py = pick_position(0.012)
        target = float(rng.choice([4.0, 5.0, 6.2, 7.7, 9.5, 11.8], p=[0.24, 0.22, 0.20, 0.16, 0.11, 0.07])) * rng.uniform(0.9, 1.12)
        paste_centered(overlay, cache[nearest_radius(radii, target)][rng.integers(0, 3)], px * S, py * S)

    # large beads, avoiding clumps of huge ones
    for _ in range(int(round(95 * area_sc))):
        px, py = pick_position(0.018)
        target = float(rng.choice([6.2, 7.7, 9.5, 11.8, 14.5, 17.8, 21.5],
                                 p=[0.20, 0.20, 0.18, 0.16, 0.12, 0.09, 0.05]))
        actual = target * sc
        if any((px - qx) ** 2 + (py - qy) ** 2 < (0.45 * (actual + qr)) ** 2 for qx, qy, qr in placed_big):
            continue
        placed_big.append((px, py, actual))
        sp = cache[nearest_radius(radii, target)][rng.integers(0, 3)]
        paste_centered(overlay, sp, px * S, py * S)

    # beads sitting at the end of the long runs, and a few along the way
    for (x0, y0, length, width, drift, amp, wavelength, phase, strength) in run_specs[:n_long]:
        pts = wavy_path(x0, y0, length, drift, amp, wavelength, phase)
        if rng.random() < 0.72:
            ex, ey = pts[-1]
            target = float(rng.choice([5.0, 6.2, 7.7, 9.5, 11.8, 14.5, 17.8],
                                      p=[0.14, 0.22, 0.23, 0.18, 0.12, 0.08, 0.03]))
            paste_centered(overlay, cache[nearest_radius(radii, target)][rng.integers(0, 3)], ex, ey)
        if len(pts) > 18 and rng.random() < 0.42:
            idx = int(len(pts) * rng.uniform(0.35, 0.8))
            ex, ey = pts[idx]
            target = float(rng.uniform(2.4, 5.0))
            paste_centered(overlay, cache[nearest_radius(radii, target)][rng.integers(0, 3)], ex, ey)

    # downsampling gives clean anti-aliasing at final size
    overlay = overlay.resize((w, h), Image.Resampling.LANCZOS)
    return overlay


# ---------------------------------------------------------------------------
# butterflies
# ---------------------------------------------------------------------------
SOURCES_DIR = ROOT / "scripts" / "sources"


def load_butterfly(index: int) -> Image.Image:
    """Load one pre-matted grey butterfly cut out from the public-domain plate."""
    path = SOURCES_DIR / f"butterfly_{index:02d}.png"
    if not path.exists():
        raise FileNotFoundError(path)
    return Image.open(path).convert("RGBA")


def blur_rgba_premultiplied(im: Image.Image, radius: float) -> Image.Image:
    if radius <= 0:
        return im
    arr = np.asarray(im, dtype=np.float32) / 255.0
    a = arr[..., 3:4]
    premul = arr[..., :3] * a
    parsed = np.concatenate([premul, a], axis=-1)
    out = np.empty_like(parsed)
    for c in range(4):
        out[..., c] = blur_f(parsed[..., c], radius)
    alpha = np.clip(out[..., 3:4], 0, 1)
    rgb = np.clip(out[..., :3] / np.clip(alpha, 1e-5, None), 0, 1)
    res = np.concatenate([rgb, alpha], axis=-1)
    return Image.fromarray((np.clip(res, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def butterfly_variant(base: Image.Image, width: float, rotation: float, flip: bool,
                      shear: float = 0.0, stretch_y: float = 1.0, blur: float = 1.2,
                      opacity: float = 0.8, grayscale_shift: float = 0.0,
                      seed: int = 0) -> Image.Image:
    """Rotate / shear / scale the butterfly, then soften and adjust opacity."""
    sp = base
    if flip:
        sp = ImageOps.mirror(sp)
    if grayscale_shift:
        arr = np.asarray(sp, dtype=np.float32)
        arr[..., :3] = np.clip(arr[..., :3] + grayscale_shift, 0, 255)
        sp = Image.fromarray(arr.astype(np.uint8), "RGBA")
    # anisotropic stretch / shear in the butterfly's own frame
    cw, ch = sp.size
    if abs(stretch_y - 1.0) > 1e-4 or abs(shear) > 1e-4:
        # forward map: x' = x, y' = stretch_y*y + shear*(x - cx)
        inv_sy = 1.0 / stretch_y
        new_h = int(round(ch * stretch_y + abs(shear) * cw)) + 4
        new_w = cw + 4
        cx, cy = cw / 2.0, ch / 2.0
        # output (x',y') -> input: x = x'-2, y = (y' - 2 - shear*(x-cx) - center_offset) / sy
        off_y = abs(shear) * cw / 2.0
        coeffs = (
            1.0, 0.0, -2.0,
            -shear * inv_sy, inv_sy, -(cy - off_y - 2.0) * inv_sy + shear * cx * inv_sy,
        )
        sp = sp.transform((new_w, new_h), Image.Transform.AFFINE, coeffs,
                          resample=Image.Resampling.BICUBIC)
    # scale to target width
    scale = width / sp.width
    sp = sp.resize((max(1, int(round(sp.width * scale))), max(1, int(round(sp.height * scale)))),
                   Image.Resampling.LANCZOS)
    if abs(rotation) > 1e-4:
        sp = sp.rotate(rotation, resample=Image.Resampling.BICUBIC, expand=True)
    if blur > 0:
        sp = blur_rgba_premultiplied(sp, blur)
    if opacity != 1.0:
        arr = np.asarray(sp, dtype=np.float32)
        arr[..., 3] *= opacity
        sp = Image.fromarray(np.clip(arr + 0.5, 0, 255).astype(np.uint8), "RGBA")
    return sp


# (source index, cx, cy, width, rotation, flip, shear, stretch_y, blur, opacity, gray_shift)
BUTTERFLY_LAYOUT = [
    # upper middle – the largest butterfly above the heading area
    (0, 0.437, 0.350, 0.124, -8.0, False, 0.06, 1.42, 1.8, 0.92, -4),
    # centre-right hero butterfly
    (1, 0.593, 0.505, 0.132, 10.0, True, -0.08, 1.48, 1.4, 0.95, -5),
    # upper right pair
    (2, 0.772, 0.376, 0.080, -18.0, False, 0.10, 1.38, 2.4, 0.80, 2),
    (4, 0.712, 0.535, 0.066, 22.0, True, 0.08, 1.30, 2.8, 0.72, 4),
    # left lower large butterfly, partly behind the future copy
    (5, 0.312, 0.603, 0.135, 16.0, False, 0.10, 1.45, 2.2, 0.86, -3),
    # little ones scattered lower down
    (3, 0.536, 0.684, 0.064, -26.0, True, 0.10, 1.30, 2.8, 0.72, 3),
    (6, 0.468, 0.793, 0.074, -38.0, False, -0.10, 1.38, 2.4, 0.70, 2),
    (7, 0.771, 0.807, 0.045, 33.0, True, 0.08, 1.30, 3.0, 0.62, 5),
    (8, 0.279, 0.382, 0.053, -24.0, False, -0.08, 1.35, 3.0, 0.64, 5),
    (9, 0.757, 0.332, 0.039, 15.0, True, -0.10, 1.30, 3.2, 0.56, 7),
    (0, 0.604, 0.965, 0.052, 6.0, True, 0.10, 1.30, 3.0, 0.58, 6),
]


def build_butterfly_group(w: int, h: int, base_sprites: list[Image.Image]) -> Image.Image:
    group = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    scale = w / FULL_W
    for i, (src, cx, cy, width_frac, rot, flip, shear, stretch_y, blur, opacity, gray_shift) in enumerate(BUTTERFLY_LAYOUT):
        sp = butterfly_variant(
            base_sprites[src],
            width=width_frac * w,
            rotation=rot,
            flip=flip,
            shear=shear,
            stretch_y=stretch_y,
            blur=blur * scale,
            opacity=opacity,
            grayscale_shift=gray_shift,
            seed=i,
        )
        paste_centered(group, sp, cx * w, cy * h)
    return group


# ---------------------------------------------------------------------------
# output
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true", help="build at half resolution for a quick look")
    args = parser.parse_args()

    if args.preview:
        w, h = FULL_W // 2, FULL_H // 2
        out_dir = WORK_DIR
    else:
        w, h = FULL_W, FULL_H
        out_dir = OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"building scene {w}x{h} ...")
    scene, _lum = build_scene(w, h)
    scene_im = ensure_rgb(scene)
    if args.preview:
        scene_im.save(out_dir / "preview_scene.png")

    print("building rain overlay ...")
    overlay = build_rain_overlay(w, h)
    if args.preview:
        overlay.save(out_dir / "preview_rain_overlay.png")

    print("building butterflies ...")
    butterfly_sources = [load_butterfly(i) for i in range(10)]
    butterfly = butterfly_sources[2]
    if args.preview:
        butterfly.save(out_dir / "preview_butterfly.png")

    group = build_butterfly_group(w, h, butterfly_sources)

    # final backgrounds
    rain_bg = Image.alpha_composite(scene_im.convert("RGBA"), overlay).convert("RGB")
    with_butterflies = Image.alpha_composite(scene_im.convert("RGBA"), group)
    with_butterflies = Image.alpha_composite(with_butterflies, overlay).convert("RGB")

    if args.preview:
        rain_bg.save(out_dir / "preview_rain_bg.jpg", quality=92)
        with_butterflies.save(out_dir / "preview_full.jpg", quality=92)
        group.save(out_dir / "preview_butterfly_group.png")
        print("preview files written to", out_dir)
    else:
        rain_bg.save(out_dir / "雨窗背景.png", optimize=True)
        with_butterflies.save(out_dir / "雨窗背景_蝴蝶.png", optimize=True)
        # lossy-but-clean web versions of the two opaque backgrounds
        rain_bg.save(out_dir / "雨窗背景.webp", quality=92, method=6)
        with_butterflies.save(out_dir / "雨窗背景_蝴蝶.webp", quality=92, method=6)
        overlay.save(out_dir / "雨面水滴纹理_透明叠加.png", optimize=True)
        butterfly.save(out_dir / "蝴蝶_半透明灰度.png", optimize=True)
        group.save(out_dir / "蝴蝶群_透明叠加.png", optimize=True)
        print("final files written to", out_dir)


if __name__ == "__main__":
    main()
