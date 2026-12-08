"""Animation physics (Hooke springs, easings, 2D particle systems, additive glow)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def ease_out_cubic(t: float) -> float:
    x = clamp(t)
    return 1.0 - (1.0 - x) ** 3


def ease_in_out_cubic(t: float) -> float:
    x = clamp(t)
    return 4.0 * x * x * x if x < 0.5 else 1.0 - ((-2.0 * x + 2.0) ** 3) / 2.0


def ease_out_expo(t: float) -> float:
    x = clamp(t)
    return 1.0 if x >= 1.0 else 1.0 - (2.0 ** (-10.0 * x))


def ease_out_back(t: float, overshoot: float = 1.70158) -> float:
    x = clamp(t)
    c3 = overshoot + 1.0
    return 1.0 + c3 * ((x - 1.0) ** 3) + overshoot * ((x - 1.0) ** 2)


def ease_out_elastic(t: float) -> float:
    x = clamp(t)
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    c4 = (2.0 * math.pi) / 3.0
    return (2.0 ** (-10.0 * x)) * math.sin((x * 10.0 - 0.75) * c4) + 1.0


def spring_value(
    t: float,
    stiffness: float = 220.0,
    damping: float = 16.0,
    mass: float = 1.0,
) -> float:
    """Analytical underdamped/critically-damped spring solver (0 -> 1 with organic overshoot)."""
    if t <= 0.0:
        return 0.0
    w0 = math.sqrt(stiffness / max(0.01, mass))
    zeta = damping / (2.0 * math.sqrt(stiffness * max(0.01, mass)))
    if zeta < 1.0:
        wd = w0 * math.sqrt(1.0 - zeta * zeta)
        envelope = math.exp(-zeta * w0 * t)
        val = 1.0 - envelope * (math.cos(wd * t) + (zeta * w0 / wd) * math.sin(wd * t))
        return val
    envelope = math.exp(-w0 * t)
    return 1.0 - envelope * (1.0 + w0 * t)


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    c = hex_color.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    if len(c) != 6:
        return (255, 255, 255)
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def add_glow(img: Image.Image, radius: float = 10.0, opacity: float = 0.65) -> Image.Image:
    """Composite a Gaussian-blurred glow halo cleanly behind an RGBA layer."""
    if radius <= 0.5 or opacity <= 0.01:
        return img
    glow = img.filter(ImageFilter.GaussianBlur(radius=radius))
    r, g, b, a = glow.split()
    a = a.point(lambda p: int(min(255, p * opacity)))
    glow = Image.merge("RGBA", (r, g, b, a))
    return Image.alpha_composite(glow, img)


@dataclass
class ParticleSystem:
    """Deterministic NumPy-backed 2D particle system supporting bursts, embers, confetti, and bokeh."""

    mode: str  # burst | rising | bokeh | confetti
    width: int
    height: int
    origin_x: float
    origin_y: float
    count: int
    primary_rgb: tuple[int, int, int]
    accent_rgb: tuple[int, int, int]
    seed: int = 42

    def __post_init__(self) -> None:
        rng = np.random.default_rng(self.seed)
        n = max(4, self.count)
        self.angles = rng.uniform(0.0, 2.0 * np.pi, n).astype(np.float32)
        scale = min(self.width, self.height) / 1080.0
        if self.mode == "burst":
            self.speeds = rng.uniform(220.0, 920.0, n).astype(np.float32) * scale
            self.sizes = rng.uniform(4.0, 14.0, n).astype(np.float32) * scale
            self.gravity = 360.0 * scale
            self.drag = 2.6
            self.starts_x = np.full(n, self.origin_x, dtype=np.float32)
            self.starts_y = np.full(n, self.origin_y, dtype=np.float32)
            self.life = rng.uniform(0.55, 1.35, n).astype(np.float32)
        elif self.mode == "rising":
            self.starts_x = rng.uniform(0.08 * self.width, 0.92 * self.width, n).astype(np.float32)
            self.starts_y = rng.uniform(0.55 * self.height, 1.05 * self.height, n).astype(np.float32)
            self.speeds = rng.uniform(90.0, 260.0, n).astype(np.float32) * scale
            self.sizes = rng.uniform(4.0, 12.0, n).astype(np.float32) * scale
            self.gravity = -40.0 * scale
            self.drag = 0.2
            self.life = rng.uniform(1.4, 3.0, n).astype(np.float32)
        elif self.mode == "confetti":
            self.starts_x = np.full(n, self.origin_x, dtype=np.float32)
            self.starts_y = np.full(n, self.origin_y, dtype=np.float32)
            self.speeds = rng.uniform(260.0, 820.0, n).astype(np.float32) * scale
            self.sizes = rng.uniform(8.0, 18.0, n).astype(np.float32) * scale
            self.gravity = 520.0 * scale
            self.drag = 1.8
            self.life = rng.uniform(1.0, 2.2, n).astype(np.float32)
        else:  # bokeh
            self.starts_x = rng.uniform(0.0, float(self.width), n).astype(np.float32)
            self.starts_y = rng.uniform(0.0, float(self.height), n).astype(np.float32)
            self.speeds = rng.uniform(14.0, 48.0, n).astype(np.float32) * scale
            self.sizes = rng.uniform(14.0, 44.0, n).astype(np.float32) * scale
            self.gravity = 0.0
            self.drag = 0.0
            self.life = np.full(n, 10.0, dtype=np.float32)

        self.phases = rng.uniform(0.0, 2.0 * np.pi, n).astype(np.float32)
        self.color_pick = rng.uniform(0.0, 1.0, n).astype(np.float32)

    def draw(self, img: Image.Image, t: float, global_alpha: float = 1.0) -> None:
        if t < 0.0 or global_alpha <= 0.01:
            return
        draw = ImageDraw.Draw(img, "RGBA")
        n = len(self.angles)
        for i in range(n):
            progress = t / float(self.life[i])
            if progress >= 1.0 and self.mode != "bokeh":
                continue

            if self.mode == "burst" or self.mode == "confetti":
                d = (1.0 - math.exp(-self.drag * t)) / max(0.01, self.drag)
                vx = math.cos(float(self.angles[i])) * float(self.speeds[i])
                vy = math.sin(float(self.angles[i])) * float(self.speeds[i])
                x = float(self.starts_x[i]) + vx * d
                y = float(self.starts_y[i]) + vy * d + 0.5 * self.gravity * (t * t)
                alpha_f = (1.0 - progress) ** 1.4
                r = max(1.5, float(self.sizes[i]) * (1.0 - 0.55 * progress))
            elif self.mode == "rising":
                x = float(self.starts_x[i]) + math.sin(t * 2.5 + float(self.phases[i])) * 26.0
                y = float(self.starts_y[i]) - float(self.speeds[i]) * t
                alpha_f = math.sin(clamp(progress) * math.pi)
                r = max(1.5, float(self.sizes[i]) * (0.7 + 0.3 * alpha_f))
            else:  # bokeh
                x = (float(self.starts_x[i]) + math.cos(float(self.angles[i])) * float(self.speeds[i]) * t) % self.width
                y = (float(self.starts_y[i]) + math.sin(float(self.angles[i])) * float(self.speeds[i]) * t) % self.height
                alpha_f = 0.14 + 0.08 * math.sin(t * 1.8 + float(self.phases[i]))
                r = float(self.sizes[i])

            a = int(clamp(alpha_f * global_alpha) * 255)
            if a <= 3:
                continue
            pick = float(self.color_pick[i])
            if pick < 0.5:
                rgb = self.accent_rgb
            elif pick < 0.85:
                rgb = self.primary_rgb
            else:
                rgb = (255, 255, 255)
            col = (rgb[0], rgb[1], rgb[2], a)

            if self.mode == "confetti":
                draw.rectangle((x - r, y - r * 0.55, x + r, y + r * 0.55), fill=col)
            else:
                draw.ellipse((x - r, y - r, x + r, y + r), fill=col)
