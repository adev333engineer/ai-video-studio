"""Programmatic RGBA Motion Graphics renderer (17 animation templates piped losslessly to FFmpeg qtrle)."""

from __future__ import annotations

import math
import subprocess
import textwrap
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from ..config import find_ffmpeg, find_system_font
from .physics import (
    ParticleSystem,
    add_glow,
    clamp,
    ease_in_out_cubic,
    ease_out_back,
    ease_out_cubic,
    ease_out_expo,
    hex_to_rgb,
    spring_value,
)

MOTION_GRAPHIC_CATALOG: dict[str, dict[str, Any]] = {
    # 1. Text Motion Graphics
    "impact_title": {
        "category": "text",
        "name": "Impact Title Slam",
        "description": "Spring slam-in title (e.g. PERFECT TIMING) with shockwave ring, sparks, and glow flash.",
        "default_duration": 2.4,
    },
    "kinetic_typography": {
        "category": "text",
        "name": "Kinetic Word-by-Word Typography",
        "description": "Words animate in sequentially with spring overshoot and dynamic accent highlight.",
        "default_duration": 3.2,
    },
    "beat_pulse_text": {
        "category": "text",
        "name": "Music Beat-Pulse Title",
        "description": "Title that scales and glows rhythmically on music BPM or exact beat timestamps.",
        "default_duration": 3.5,
    },
    # 2. Gameplay Motion Graphics
    "kill_notification": {
        "category": "gameplay",
        "name": "Esports Kill / Action Notification",
        "description": "Sliding FPS/esports killfeed alert with weapon/action badge and light sweep.",
        "default_duration": 2.8,
    },
    "health_bar_hud": {
        "category": "gameplay",
        "name": "Animated Gameplay HUD Health Bar",
        "description": "Custom game HP / Boss bar with animated damage drain, ghost bar, and critical pulse.",
        "default_duration": 3.0,
    },
    "score_counter": {
        "category": "gameplay",
        "name": "Animated Score / Stat Counter",
        "description": "Smooth animated numeric counter with spring pop when hitting the final score.",
        "default_duration": 2.6,
    },
    "victory_banner": {
        "category": "gameplay",
        "name": "Victory / Highlight Crest Banner",
        "description": "Glowing esports victory crest with geometric ribbons, light sweep, and rising embers.",
        "default_duration": 3.2,
    },
    # 3. Dynamic Effects
    "particle_burst": {
        "category": "dynamic_effects",
        "name": "Radial Impact Particle Burst",
        "description": "Explosive sparks, shockwave ring, and optional confetti burst with alpha transparency.",
        "default_duration": 1.8,
    },
    "impact_flash": {
        "category": "dynamic_effects",
        "name": "Radial Glow & Impact Flash",
        "description": "Short radial bloom and flare flash synchronized to an action frame.",
        "default_duration": 0.7,
    },
    "animated_mask_reveal": {
        "category": "dynamic_effects",
        "name": "Animated Geometric Wipe / Iris Accent",
        "description": "Stylized animated accent bars and radial wipe transition overlay.",
        "default_duration": 1.2,
    },
    # 4. Informational Graphics
    "stat_bar_chart": {
        "category": "informational",
        "name": "Animated Stat Bar Chart / Ranking",
        "description": "Spring-animated horizontal bars with live percentage/value readouts.",
        "default_duration": 4.0,
    },
    "comparison_card": {
        "category": "informational",
        "name": "VS / Before-After Comparison Card",
        "description": "Animated dual-panel comparison graphic with glowing VS divider.",
        "default_duration": 3.8,
    },
    "animated_callout": {
        "category": "informational",
        "name": "Target Pointer Callout",
        "description": "Pulsing target reticle + animated leader line + expanding explanation box.",
        "default_duration": 3.2,
    },
    # 5. Cinematic Graphics
    "cinematic_intro": {
        "category": "cinematic",
        "name": "Cinematic Multi-Layer Intro",
        "description": "Animated full-screen studio intro with expanding accent bar, bokeh particles, and title reveal.",
        "default_duration": 3.2,
    },
    "cinematic_outro": {
        "category": "cinematic",
        "name": "Cinematic End-Screen Outro",
        "description": "Animated outro card with glowing Subscribe / CTA pill pulse and drifting particles.",
        "default_duration": 3.5,
    },
    "animated_lower_third": {
        "category": "cinematic",
        "name": "Broadcast Animated Lower-Third",
        "description": "Spring-animated accent stripe + sliding title/subtitle card with smooth exit.",
        "default_duration": 3.6,
    },
    "logo_reveal": {
        "category": "cinematic",
        "name": "Animated Logo Reveal",
        "description": "Animates any PNG logo with spring pop, shockwave halo, and diagonal light sweep.",
        "default_duration": 2.8,
    },
}


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    fp = find_system_font(bold=bold)
    if fp:
        try:
            return ImageFont.truetype(fp, size=max(10, int(size)))
        except Exception:
            pass
    return ImageFont.load_default()


def _text_size(draw: ImageDraw.ImageDraw, text: str, font: Any) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def _resolve_anchor(position: str, w: int, h: int, x: float, y: float) -> tuple[float, float]:
    if position == "top":
        return w * 0.5, h * 0.16
    if position == "bottom":
        return w * 0.5, h * 0.80
    if position == "top_left":
        return w * 0.24, h * 0.16
    if position == "top_right":
        return w * 0.76, h * 0.16
    if position == "bottom_left":
        return w * 0.28, h * 0.82
    if position == "bottom_right":
        return w * 0.72, h * 0.82
    if position == "custom":
        return w * clamp(x), h * clamp(y)
    return w * 0.5, h * 0.5


class MotionGraphicsEngine:
    """Renders parameterized, code-driven RGBA motion graphics into lossless alpha MOV overlays."""

    def list_catalog(self) -> list[dict[str, Any]]:
        return [{"type": k, **v} for k, v in MOTION_GRAPHIC_CATALOG.items()]

    def render(
        self,
        graphic_type: str,
        output_path: str | Path,
        width: int = 1920,
        height: int = 1080,
        fps: float = 30.0,
        duration: float | None = None,
        title: str = "PERFECT TIMING",
        subtitle: str = "",
        primary_color: str = "#FFFFFF",
        accent_color: str = "#FACC15",
        bg_color: str = "#0B1020",
        font_size: int = 76,
        position: str = "center",
        x: float = 0.5,
        y: float = 0.5,
        intensity: float = 0.85,
        particles: bool = True,
        seed: int = 42,
        params: dict[str, Any] | None = None,
        preview_frame_path: str | Path | None = None,
    ) -> dict[str, Any]:
        if graphic_type not in MOTION_GRAPHIC_CATALOG:
            raise ValueError(
                f"Unknown motion graphic '{graphic_type}'. Available: {list(MOTION_GRAPHIC_CATALOG.keys())}"
            )

        out = Path(output_path).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        w = int(width) - (int(width) % 2)
        h = int(height) - (int(height) % 2)
        eff_fps = float(fps or 30.0)
        dur = max(0.3, min(20.0, float(duration or MOTION_GRAPHIC_CATALOG[graphic_type]["default_duration"])))
        total_frames = max(2, int(round(dur * eff_fps)))
        extra = dict(params or {})

        prim_rgb = hex_to_rgb(primary_color)
        acc_rgb = hex_to_rgb(accent_color)
        bg_rgb = hex_to_rgb(bg_color)
        cx, cy = _resolve_anchor(position, w, h, x, y)
        scale_unit = min(w, h) / 1080.0
        base_font_px = max(22, int(font_size * max(0.62, scale_unit)))

        # Pre-initialize deterministic particle system if relevant
        psys: ParticleSystem | None = None
        if particles:
            if graphic_type in ("impact_title", "particle_burst", "logo_reveal"):
                pmode = extra.get("particle_mode", "burst")
                psys = ParticleSystem(pmode, w, h, cx, cy, int(42 * max(0.5, intensity)), prim_rgb, acc_rgb, seed=seed)
            elif graphic_type in ("victory_banner", "cinematic_outro"):
                psys = ParticleSystem("rising", w, h, cx, cy, int(34 * max(0.5, intensity)), prim_rgb, acc_rgb, seed=seed)
            elif graphic_type in ("cinematic_intro",):
                psys = ParticleSystem("bokeh", w, h, cx, cy, 24, prim_rgb, acc_rgb, seed=seed)

        # Preload logo if logo_reveal
        logo_img: Image.Image | None = None
        if graphic_type == "logo_reveal" and extra.get("logo_path") and Path(str(extra["logo_path"])).exists():
            logo_img = Image.open(str(extra["logo_path"])).convert("RGBA")

        # Stream RGBA frames directly into FFmpeg qtrle (.mov lossless alpha)
        ffmpeg = find_ffmpeg()
        cmd = [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-s",
            f"{w}x{h}",
            "-pix_fmt",
            "rgba",
            "-r",
            f"{eff_fps:.3f}",
            "-i",
            "-",
            "-c:v",
            "qtrle",
            "-pix_fmt",
            "argb",
            str(out),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        assert proc.stdin is not None
        assert proc.stderr is not None

        preview_idx = max(1, min(total_frames - 1, int(total_frames * 0.42)))
        preview_saved: str | None = None

        try:
            for idx in range(total_frames):
                t = idx / eff_fps
                frame = self._render_frame(
                    graphic_type=graphic_type,
                    t=t,
                    dur=dur,
                    w=w,
                    h=h,
                    cx=cx,
                    cy=cy,
                    scale_unit=scale_unit,
                    font_px=base_font_px,
                    title=title,
                    subtitle=subtitle,
                    prim_rgb=prim_rgb,
                    acc_rgb=acc_rgb,
                    bg_rgb=bg_rgb,
                    intensity=intensity,
                    psys=psys,
                    logo_img=logo_img,
                    extra=extra,
                )
                if preview_frame_path and idx == preview_idx:
                    p_out = Path(preview_frame_path)
                    p_out.parent.mkdir(parents=True, exist_ok=True)
                    frame.save(p_out, format="PNG")
                    preview_saved = str(p_out)
                proc.stdin.write(frame.tobytes())
        finally:
            proc.stdin.close()
            stderr_txt = proc.stderr.read().decode("utf-8", errors="replace").strip()
            rc = proc.wait()

        if rc != 0 or not out.exists():
            raise RuntimeError(f"Motion graphic encode failed ({graphic_type}): {stderr_txt}")

        return {
            "ok": True,
            "graphic_type": graphic_type,
            "rendered_path": str(out),
            "preview_frame_path": preview_saved,
            "width": w,
            "height": h,
            "fps": eff_fps,
            "duration": dur,
            "frames": total_frames,
        }

    def _render_frame(
        self,
        graphic_type: str,
        t: float,
        dur: float,
        w: int,
        h: int,
        cx: float,
        cy: float,
        scale_unit: float,
        font_px: int,
        title: str,
        subtitle: str,
        prim_rgb: tuple[int, int, int],
        acc_rgb: tuple[int, int, int],
        bg_rgb: tuple[int, int, int],
        intensity: float,
        psys: ParticleSystem | None,
        logo_img: Image.Image | None,
        extra: dict[str, Any],
    ) -> Image.Image:
        # Smooth exit envelope during final 0.35s
        exit_len = min(0.35, dur * 0.25)
        exit_alpha = 1.0 if t < (dur - exit_len) else clamp((dur - t) / max(0.01, exit_len))

        # Full-screen opaque backgrounds for cinematic intro / outro
        if graphic_type in ("cinematic_intro", "cinematic_outro"):
            bg_a = int(255 * clamp(t / 0.25) * exit_alpha)
            img = Image.new("RGBA", (w, h), (*bg_rgb, bg_a))
        else:
            img = Image.new("RGBA", (w, h), (0, 0, 0, 0))

        draw = ImageDraw.Draw(img, "RGBA")

        # ------------------------------------------------------------------
        # 1. TEXT MOTION GRAPHICS
        # ------------------------------------------------------------------
        if graphic_type == "impact_title":
            # Radial shockwave ring + particles + spring slam title
            ring_p = clamp(t / 0.55)
            if ring_p < 1.0:
                rr = int((40 + 380 * ease_out_expo(ring_p)) * scale_unit)
                ra = int(230 * (1.0 - ring_p) * exit_alpha)
                lw = max(3, int((18 * (1.0 - ring_p) + 2) * scale_unit))
                draw.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(*acc_rgb, ra), width=lw)

            # Brief radial flash behind text at t=0..0.18s
            if t < 0.20:
                fp = 1.0 - t / 0.20
                fr = int(260 * scale_unit * (0.6 + 0.8 * (1.0 - fp)))
                draw.ellipse((cx - fr, cy - fr, cx + fr, cy + fr), fill=(*acc_rgb, int(130 * fp)))

            if psys:
                psys.draw(img, t, global_alpha=exit_alpha)

            # Spring slam scale (starts big at 1.9x -> slams into 1.0x with overshoot!)
            sp = spring_value(t, stiffness=280.0, damping=14.0)
            scale_t = max(0.6, 1.85 - 0.85 * sp)
            # Micro impact tremor right after slam
            shake_amp = 10.0 * intensity * scale_unit * math.exp(-t * 10.0)
            sx = shake_amp * math.sin(t * 75.0)
            sy = shake_amp * math.cos(t * 92.0)

            cur_px = max(24, int(font_px * 1.15 * scale_t))
            font = _load_font(cur_px, bold=True)
            sub_font = _load_font(max(18, int(font_px * 0.44)), bold=True)
            text_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            td = ImageDraw.Draw(text_layer, "RGBA")

            tw, th = _text_size(td, title, font)
            tx = cx - tw * 0.5 + sx
            ty = cy - th * 0.5 + sy
            alpha = int(255 * clamp(t / 0.08) * exit_alpha)

            # Angled dark pill banner behind text for razor-sharp readability on chaotic gameplay
            pad_x, pad_y = int(38 * scale_unit), int(20 * scale_unit)
            draw.rounded_rectangle(
                (tx - pad_x, ty - pad_y, tx + tw + pad_x, ty + th + pad_y),
                radius=int(18 * scale_unit),
                fill=(*bg_rgb, int(195 * clamp(t / 0.12) * exit_alpha)),
                outline=(*acc_rgb, int(235 * exit_alpha)),
                width=max(3, int(4 * scale_unit)),
            )
            # Thick outline + accent shadow + crisp primary fill
            stroke = max(3, int(6 * scale_unit))
            td.text((tx + 4, ty + 6), title, font=font, fill=(0, 0, 0, int(alpha * 0.85)))
            td.text(
                (tx, ty),
                title,
                font=font,
                fill=(*prim_rgb, alpha),
                stroke_width=stroke,
                stroke_fill=(10, 14, 24, alpha),
            )
            if subtitle and t > 0.18:
                sub_p = ease_out_cubic((t - 0.18) / 0.25)
                stw, sth = _text_size(td, subtitle, sub_font)
                stx = cx - stw * 0.5
                sty = ty + th + pad_y + int(18 * scale_unit) + int((1.0 - sub_p) * 24 * scale_unit)
                sa = int(255 * sub_p * exit_alpha)
                td.text((stx + 2, sty + 3), subtitle, font=sub_font, fill=(0, 0, 0, int(sa * 0.8)))
                td.text((stx, sty), subtitle, font=sub_font, fill=(*acc_rgb, sa))

            text_layer = add_glow(text_layer, radius=10.0 * scale_unit, opacity=0.55 * intensity)
            return Image.alpha_composite(img, text_layer)

        if graphic_type == "kinetic_typography":
            words = title.split() or [title]
            per_w = max(0.18, (dur - exit_len - 0.2) / len(words))
            font = _load_font(int(font_px * 0.95), bold=True)
            layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ld = ImageDraw.Draw(layer, "RGBA")

            # Compute layout centered cleanly on 1-2 lines
            lines = textwrap.wrap(title, width=max(12, int(extra.get("wrap_chars", 20)))) or [title]
            line_h = int(font_px * 1.25)
            start_y = cy - (len(lines) * line_h) * 0.5
            word_global_i = 0

            for li, line in enumerate(lines):
                lwords = line.split()
                total_lw = sum(_text_size(ld, lw + " ", font)[0] for lw in lwords)
                cur_x = cx - total_lw * 0.5
                ly = start_y + li * line_h
                for lw in lwords:
                    onset = word_global_i * per_w
                    word_global_i += 1
                    wt = t - onset
                    ww, wh = _text_size(ld, lw + " ", font)
                    if wt >= 0:
                        sp = spring_value(wt, stiffness=260.0, damping=17.0)
                        dy = (1.0 - sp) * 42.0 * scale_unit
                        is_active = 0.0 <= wt <= per_w * 1.15
                        col = acc_rgb if is_active else prim_rgb
                        a = int(255 * clamp(wt / 0.12) * exit_alpha)
                        ld.text(
                            (cur_x, ly + dy),
                            lw,
                            font=font,
                            fill=(*col, a),
                            stroke_width=max(2, int(4 * scale_unit)),
                            stroke_fill=(8, 12, 22, a),
                        )
                    cur_x += ww

            return Image.alpha_composite(img, add_glow(layer, radius=7.0 * scale_unit, opacity=0.4))

        if graphic_type == "beat_pulse_text":
            bpm = float(extra.get("bpm", 124.0))
            beat_times: list[float] = extra.get("beats", [])
            pulse = 0.0
            if beat_times:
                for bt in beat_times:
                    dt = t - float(bt)
                    if 0.0 <= dt < 0.30:
                        pulse = max(pulse, math.exp(-dt * 12.0))
            else:
                beat_period = 60.0 / max(40.0, bpm)
                phase = (t % beat_period) / beat_period
                pulse = math.exp(-phase * 7.5)

            sc = 1.0 + 0.18 * intensity * pulse
            font = _load_font(int(font_px * sc), bold=True)
            layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ld = ImageDraw.Draw(layer, "RGBA")
            tw, th = _text_size(ld, title, font)
            a = int(255 * clamp(t / 0.2) * exit_alpha)
            col = tuple(int(prim_rgb[i] + (acc_rgb[i] - prim_rgb[i]) * pulse) for i in range(3))
            ld.text(
                (cx - tw * 0.5, cy - th * 0.5),
                title,
                font=font,
                fill=(*col, a),
                stroke_width=max(3, int(5 * scale_unit)),
                stroke_fill=(0, 0, 0, a),
            )
            return Image.alpha_composite(img, add_glow(layer, radius=(8 + 14 * pulse) * scale_unit, opacity=0.55))

        # ------------------------------------------------------------------
        # 2. GAMEPLAY MOTION GRAPHICS
        # ------------------------------------------------------------------
        if graphic_type == "kill_notification":
            # Sliding esports killfeed toast (defaults to top_right unless overridden)
            in_p = spring_value(t, stiffness=210.0, damping=18.0)
            slide_off = (1.0 - in_p) * 380.0 * scale_unit + (1.0 - exit_alpha) * 260.0 * scale_unit
            box_w = int(min(w * 0.62, 540 * scale_unit))
            box_h = int(96 * scale_unit)
            bx = int(clamp(cx - box_w * 0.5, 24, w - box_w - 24) + slide_off)
            by = int(clamp(cy - box_h * 0.5, 24, h - box_h - 24))
            a = int(255 * clamp(t / 0.15) * exit_alpha)

            # Base sleek card
            draw.rounded_rectangle(
                (bx, by, bx + box_w, by + box_h),
                radius=int(14 * scale_unit),
                fill=(*bg_rgb, int(a * 0.88)),
                outline=(*acc_rgb, int(a * 0.85)),
                width=max(2, int(3 * scale_unit)),
            )
            # Left glowing badge square
            badge_w = int(78 * scale_unit)
            draw.rounded_rectangle(
                (bx, by, bx + badge_w, by + box_h),
                radius=int(14 * scale_unit),
                fill=(*acc_rgb, a),
            )
            badge_txt = str(extra.get("badge", "KO"))[:4]
            bfont = _load_font(int(34 * scale_unit), bold=True)
            bw, bh = _text_size(draw, badge_txt, bfont)
            draw.text((bx + (badge_w - bw) * 0.5, by + (box_h - bh) * 0.5 - 2), badge_txt, font=bfont, fill=(10, 14, 24, a))

            tfont = _load_font(int(30 * scale_unit), bold=True)
            sfont = _load_font(int(21 * scale_unit), bold=False)
            draw.text((bx + badge_w + int(18 * scale_unit), by + int(16 * scale_unit)), title[:36], font=tfont, fill=(*prim_rgb, a))
            sub_txt = subtitle or str(extra.get("weapon", "HEADSHOT · +100"))
            draw.text((bx + badge_w + int(18 * scale_unit), by + int(54 * scale_unit)), sub_txt[:42], font=sfont, fill=(*acc_rgb, a))

            # Glossy diagonal light sweep at t=0.35..0.95s
            if 0.35 <= t <= 0.95:
                sp = (t - 0.35) / 0.60
                sx = int(bx + sp * box_w)
                sw = int(42 * scale_unit)
                draw.rectangle((max(bx, sx - sw), by, min(bx + box_w, sx + sw), by + box_h), fill=(255, 255, 255, int(65 * math.sin(sp * math.pi))))
            return img

        if graphic_type == "health_bar_hud":
            hp_from = float(extra.get("hp_from", 100.0))
            hp_to = float(extra.get("hp_to", 18.0))
            hp_max = max(1.0, float(extra.get("hp_max", 100.0)))
            drain_p = ease_in_out_cubic((t - 0.35) / max(0.3, dur - 1.0))
            ghost_p = ease_out_cubic((t - 0.65) / max(0.3, dur - 1.1))
            cur_hp = hp_from + (hp_to - hp_from) * drain_p
            ghost_hp = hp_from + (hp_to - hp_from) * ghost_p

            bar_w = int(min(w * 0.72, 620 * scale_unit))
            bar_h = int(34 * scale_unit)
            bx = int(cx - bar_w * 0.5)
            by = int(cy - bar_h * 0.5)
            a = int(255 * clamp(t / 0.2) * exit_alpha)

            lfont = _load_font(int(26 * scale_unit), bold=True)
            draw.text((bx, by - int(36 * scale_unit)), f"{title}   {int(round(cur_hp))}/{int(hp_max)} HP", font=lfont, fill=(*prim_rgb, a))
            draw.rounded_rectangle((bx, by, bx + bar_w, by + bar_h), radius=int(10 * scale_unit), fill=(*bg_rgb, int(a * 0.88)), outline=(255, 255, 255, int(a * 0.45)), width=2)

            # Delayed white/amber damage ghost bar
            gw = max(0, int(bar_w * clamp(ghost_hp / hp_max)))
            if gw > 4:
                draw.rounded_rectangle((bx + 3, by + 3, bx + gw - 3, by + bar_h - 3), radius=int(8 * scale_unit), fill=(251, 191, 36, int(a * 0.85)))

            # Active HP fill (pulses red when critical < 30%)
            cw = max(0, int(bar_w * clamp(cur_hp / hp_max)))
            fill_rgb = (239, 68, 68) if (cur_hp / hp_max) < 0.32 else acc_rgb
            if (cur_hp / hp_max) < 0.32 and int(t * 8) % 2 == 0:
                fill_rgb = (255, 110, 110)
            if cw > 4:
                draw.rounded_rectangle((bx + 3, by + 3, bx + cw - 3, by + bar_h - 3), radius=int(8 * scale_unit), fill=(*fill_rgb, a))
            return img

        if graphic_type == "score_counter":
            start_v = float(extra.get("start_value", 0))
            end_v = float(extra.get("end_value", 1646))
            prefix = str(extra.get("prefix", ""))
            suffix = str(extra.get("suffix", ""))
            p = ease_out_expo(clamp((t - 0.15) / max(0.3, dur - 0.9)))
            val = int(round(start_v + (end_v - start_v) * p))
            pop = 1.0 + 0.18 * math.exp(-max(0.0, t - (dur - 0.75)) * 12.0) if t >= dur - 0.75 else 1.0

            nfont = _load_font(int(font_px * 1.25 * pop), bold=True)
            lfont = _load_font(int(font_px * 0.42), bold=True)
            num_txt = f"{prefix}{val:,}{suffix}"
            nw, nh = _text_size(draw, num_txt, nfont)
            lw, lh = _text_size(draw, title, lfont)
            box_w = max(nw, lw) + int(84 * scale_unit)
            box_h = nh + lh + int(54 * scale_unit)
            bx, by = int(cx - box_w * 0.5), int(cy - box_h * 0.5)
            a = int(255 * clamp(t / 0.18) * exit_alpha)

            draw.rounded_rectangle((bx, by, bx + box_w, by + box_h), radius=int(20 * scale_unit), fill=(*bg_rgb, int(a * 0.86)), outline=(*acc_rgb, a), width=max(3, int(4 * scale_unit)))
            draw.text((cx - lw * 0.5, by + int(16 * scale_unit)), title, font=lfont, fill=(*acc_rgb, a))
            draw.text((cx - nw * 0.5, by + lh + int(24 * scale_unit)), num_txt, font=nfont, fill=(*prim_rgb, a))
            return img

        if graphic_type == "victory_banner":
            if psys:
                psys.draw(img, t, global_alpha=exit_alpha)
            sp = spring_value(t, stiffness=220.0, damping=16.0)
            banner_w = int(min(w * 0.86, 860 * scale_unit) * clamp(sp, 0.1, 1.08))
            banner_h = int(170 * scale_unit)
            bx, by = int(cx - banner_w * 0.5), int(cy - banner_h * 0.5)
            a = int(255 * clamp(t / 0.16) * exit_alpha)

            layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ld = ImageDraw.Draw(layer, "RGBA")
            # Golden/accent top & bottom victory ribbons
            ld.rounded_rectangle((bx, by, bx + banner_w, by + banner_h), radius=int(22 * scale_unit), fill=(*bg_rgb, int(a * 0.90)), outline=(*acc_rgb, a), width=max(4, int(5 * scale_unit)))
            ld.rectangle((bx + int(24 * scale_unit), by + int(14 * scale_unit), bx + banner_w - int(24 * scale_unit), by + int(20 * scale_unit)), fill=(*acc_rgb, a))
            ld.rectangle((bx + int(24 * scale_unit), by + banner_h - int(20 * scale_unit), bx + banner_w - int(24 * scale_unit), by + banner_h - int(14 * scale_unit)), fill=(*acc_rgb, a))

            tfont = _load_font(int(font_px * 0.95), bold=True)
            sfont = _load_font(int(font_px * 0.42), bold=True)
            tw, th = _text_size(ld, title, tfont)
            ld.text((cx - tw * 0.5, by + int(34 * scale_unit)), title, font=tfont, fill=(*prim_rgb, a))
            if subtitle:
                sw, sh = _text_size(ld, subtitle, sfont)
                ld.text((cx - sw * 0.5, by + int(38 * scale_unit) + th + int(10 * scale_unit)), subtitle, font=sfont, fill=(*acc_rgb, a))

            return Image.alpha_composite(img, add_glow(layer, radius=12.0 * scale_unit, opacity=0.55))

        # ------------------------------------------------------------------
        # 3. DYNAMIC EFFECTS
        # ------------------------------------------------------------------
        if graphic_type == "particle_burst":
            ring_p = clamp(t / 0.5)
            if ring_p < 1.0:
                rr = int((30 + 460 * ease_out_expo(ring_p)) * scale_unit)
                draw.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(*acc_rgb, int(230 * (1.0 - ring_p))), width=max(3, int(14 * (1.0 - ring_p) * scale_unit)))
            if psys:
                psys.draw(img, t, global_alpha=exit_alpha)
            return add_glow(img, radius=8.0 * scale_unit, opacity=0.5)

        if graphic_type == "impact_flash":
            peak_t = 0.08
            env = clamp(t / peak_t) if t < peak_t else math.exp(-(t - peak_t) * 6.5)
            a = int(clamp(env * intensity) * 210)
            img = Image.new("RGBA", (w, h), (*acc_rgb, int(a * 0.45)))
            d2 = ImageDraw.Draw(img, "RGBA")
            r = int(min(w, h) * (0.35 + 0.55 * clamp(t / max(0.1, dur))))
            d2.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255, a))
            return add_glow(img, radius=24.0 * scale_unit, opacity=0.8)

        if graphic_type == "animated_mask_reveal":
            p = ease_in_out_cubic(clamp(t / max(0.2, dur)))
            band_w = int(w * 0.22 * math.sin(p * math.pi))
            lead_x = int(-w * 0.2 + w * 1.4 * p)
            draw.polygon(
                [(lead_x, 0), (lead_x + band_w, 0), (lead_x + band_w - int(w * 0.15), h), (lead_x - int(w * 0.15), h)],
                fill=(*acc_rgb, int(220 * math.sin(p * math.pi))),
            )
            return add_glow(img, radius=10.0 * scale_unit, opacity=0.5)

        # ------------------------------------------------------------------
        # 4. INFORMATIONAL GRAPHICS
        # ------------------------------------------------------------------
        if graphic_type == "stat_bar_chart":
            items = extra.get(
                "items",
                [
                    {"label": "YouTube 16:9", "value": 92},
                    {"label": "TikTok 9:16", "value": 86},
                    {"label": "IG Reels", "value": 78},
                ],
            )
            card_w = int(min(w * 0.82, 760 * scale_unit))
            row_h = int(68 * scale_unit)
            card_h = int(104 * scale_unit) + len(items) * row_h
            bx, by = int(cx - card_w * 0.5), int(cy - card_h * 0.5)
            a = int(255 * clamp(t / 0.22) * exit_alpha)

            draw.rounded_rectangle((bx, by, bx + card_w, by + card_h), radius=int(20 * scale_unit), fill=(*bg_rgb, int(a * 0.90)), outline=(*acc_rgb, int(a * 0.7)), width=3)
            hfont = _load_font(int(34 * scale_unit), bold=True)
            lfont = _load_font(int(24 * scale_unit), bold=True)
            draw.text((bx + int(28 * scale_unit), by + int(22 * scale_unit)), title, font=hfont, fill=(*prim_rgb, a))

            max_val = max(1.0, max(float(it.get("value", 1)) for it in items))
            bar_max_w = card_w - int(56 * scale_unit)
            for idx, item in enumerate(items):
                ry = by + int(86 * scale_unit) + idx * row_h
                val = float(item.get("value", 0))
                bar_p = spring_value(max(0.0, t - 0.2 - idx * 0.14), stiffness=160.0, damping=18.0)
                cur_v = val * clamp(bar_p, 0.0, 1.05)
                draw.text((bx + int(28 * scale_unit), ry), str(item.get("label", "")), font=lfont, fill=(226, 232, 240, a))
                val_str = f"{int(round(cur_v))}{extra.get('unit', '%')}"
                vw, _ = _text_size(draw, val_str, lfont)
                draw.text((bx + card_w - int(28 * scale_unit) - vw, ry), val_str, font=lfont, fill=(*acc_rgb, a))

                ty = ry + int(34 * scale_unit)
                bh = int(18 * scale_unit)
                draw.rounded_rectangle((bx + int(28 * scale_unit), ty, bx + int(28 * scale_unit) + bar_max_w, ty + bh), radius=int(8 * scale_unit), fill=(30, 41, 59, a))
                fw = max(6, int(bar_max_w * clamp(cur_v / max_val)))
                draw.rounded_rectangle((bx + int(28 * scale_unit), ty, bx + int(28 * scale_unit) + fw, ty + bh), radius=int(8 * scale_unit), fill=(*acc_rgb, a))
            return img

        if graphic_type == "comparison_card":
            left_lbl = str(extra.get("left_label", "ANTES"))
            left_val = str(extra.get("left_value", "Raw Footage"))
            right_lbl = str(extra.get("right_label", "DESPUÉS"))
            right_val = str(extra.get("right_value", "AI Video Studio"))

            sp = spring_value(t, stiffness=190.0, damping=18.0)
            card_w = int(min(w * 0.86, 840 * scale_unit))
            card_h = int(230 * scale_unit)
            bx, by = int(cx - card_w * 0.5), int(cy - card_h * 0.5)
            a = int(255 * clamp(t / 0.2) * exit_alpha)
            off = int((1.0 - clamp(sp, 0.0, 1.05)) * 120 * scale_unit)

            half = card_w // 2 - int(16 * scale_unit)
            draw.rounded_rectangle((bx - off, by, bx + half - off, by + card_h), radius=int(18 * scale_unit), fill=(*bg_rgb, int(a * 0.9)), outline=(148, 163, 184, a), width=3)
            draw.rounded_rectangle((bx + card_w - half + off, by, bx + card_w + off, by + card_h), radius=int(18 * scale_unit), fill=(*bg_rgb, int(a * 0.94)), outline=(*acc_rgb, a), width=4)

            hfont = _load_font(int(30 * scale_unit), bold=True)
            vfont = _load_font(int(40 * scale_unit), bold=True)
            draw.text((bx + int(26 * scale_unit) - off, by + int(28 * scale_unit)), left_lbl, font=hfont, fill=(148, 163, 184, a))
            draw.text((bx + int(26 * scale_unit) - off, by + int(90 * scale_unit)), left_val[:18], font=vfont, fill=(*prim_rgb, a))
            draw.text((bx + card_w - half + int(26 * scale_unit) + off, by + int(28 * scale_unit)), right_lbl, font=hfont, fill=(*acc_rgb, a))
            draw.text((bx + card_w - half + int(26 * scale_unit) + off, by + int(90 * scale_unit)), right_val[:18], font=vfont, fill=(*prim_rgb, a))

            # Center VS badge
            vr = int(38 * scale_unit * clamp(sp, 0.2, 1.1))
            draw.ellipse((cx - vr, cy - vr, cx + vr, cy + vr), fill=(*acc_rgb, a))
            vw, vh = _text_size(draw, "VS", hfont)
            draw.text((cx - vw * 0.5, cy - vh * 0.5 - 2), "VS", font=hfont, fill=(10, 14, 24, a))
            return img

        if graphic_type == "animated_callout":
            target_x = float(extra.get("target_x", 0.38)) * w
            target_y = float(extra.get("target_y", 0.56)) * h
            p_line = ease_out_cubic(clamp(t / 0.35))
            p_box = ease_out_back(clamp((t - 0.22) / 0.35))
            a = int(255 * clamp(t / 0.15) * exit_alpha)

            # Pulsing target reticle
            pulse_r = int((18 + 10 * math.sin(t * 7.0)) * scale_unit)
            draw.ellipse((target_x - pulse_r, target_y - pulse_r, target_x + pulse_r, target_y + pulse_r), outline=(*acc_rgb, a), width=max(3, int(4 * scale_unit)))
            draw.ellipse((target_x - 6, target_y - 6, target_x + 6, target_y + 6), fill=(*acc_rgb, a))

            # Animated elbow line to label box
            knee_x = target_x + (110 * scale_unit) * p_line
            knee_y = target_y - (95 * scale_unit) * p_line
            draw.line([(target_x, target_y), (knee_x, knee_y)], fill=(*acc_rgb, a), width=max(3, int(4 * scale_unit)))

            if t > 0.20:
                tfont = _load_font(int(30 * scale_unit), bold=True)
                sfont = _load_font(int(21 * scale_unit), bold=False)
                tw, th = _text_size(draw, title, tfont)
                sw, sh = _text_size(draw, subtitle, sfont) if subtitle else (0, 0)
                bw = int((max(tw, sw) + 46 * scale_unit) * clamp(p_box, 0.1, 1.05))
                bh = int((th + (sh + 12 if subtitle else 0) + 34 * scale_unit))
                bx = int(min(w - bw - 20, knee_x))
                by = int(max(20, knee_y - bh * 0.5))
                draw.rounded_rectangle((bx, by, bx + bw, by + bh), radius=int(12 * scale_unit), fill=(*bg_rgb, int(a * 0.90)), outline=(*acc_rgb, a), width=3)
                draw.text((bx + int(20 * scale_unit), by + int(14 * scale_unit)), title, font=tfont, fill=(*prim_rgb, a))
                if subtitle:
                    draw.text((bx + int(20 * scale_unit), by + th + int(20 * scale_unit)), subtitle, font=sfont, fill=(*acc_rgb, a))
            return img

        # ------------------------------------------------------------------
        # 5. CINEMATIC GRAPHICS
        # ------------------------------------------------------------------
        if graphic_type in ("cinematic_intro", "cinematic_outro"):
            if psys:
                psys.draw(img, t, global_alpha=exit_alpha)
            bar_p = ease_out_expo(clamp(t / 0.55))
            title_p = spring_value(max(0.0, t - 0.18), stiffness=180.0, damping=18.0)
            sub_p = ease_out_cubic(clamp((t - 0.45) / 0.45))
            a = int(255 * clamp(t / 0.25) * exit_alpha)

            # Expanding luminous accent bar
            bar_w = int(min(w * 0.34, 320 * scale_unit) * bar_p)
            bar_h = max(6, int(8 * scale_unit))
            bar_y = int(cy - 88 * scale_unit)
            draw.rounded_rectangle((cx - bar_w * 0.5, bar_y, cx + bar_w * 0.5, bar_y + bar_h), radius=bar_h // 2, fill=(*acc_rgb, a))

            layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ld = ImageDraw.Draw(layer, "RGBA")
            tfont = _load_font(int(font_px * 1.05), bold=True)
            sfont = _load_font(int(font_px * 0.44), bold=False)

            tw, th = _text_size(ld, title, tfont)
            ty = cy - th * 0.5 + (1.0 - title_p) * 38 * scale_unit
            ld.text((cx - tw * 0.5, ty), title, font=tfont, fill=(*prim_rgb, int(a * clamp(title_p))))

            if subtitle:
                sw, sh = _text_size(ld, subtitle, sfont)
                sy = ty + th + int(24 * scale_unit)
                if graphic_type == "cinematic_outro":
                    # Pulsing Subscribe/CTA pill
                    pulse = 1.0 + 0.05 * math.sin(t * 6.0)
                    pw = int((sw + 64 * scale_unit) * pulse)
                    ph = int((sh + 28 * scale_unit) * pulse)
                    ld.rounded_rectangle((cx - pw * 0.5, sy, cx + pw * 0.5, sy + ph), radius=ph // 2, fill=(*acc_rgb, int(a * sub_p)))
                    ld.text((cx - sw * 0.5, sy + (ph - sh) * 0.5 - 2), subtitle, font=sfont, fill=(10, 14, 24, int(a * sub_p)))
                else:
                    ld.text((cx - sw * 0.5, sy), subtitle, font=sfont, fill=(203, 213, 225, int(a * sub_p)))

            return Image.alpha_composite(img, add_glow(layer, radius=10.0 * scale_unit, opacity=0.5))

        if graphic_type == "animated_lower_third":
            bar_p = spring_value(t, stiffness=240.0, damping=19.0)
            txt_p = ease_out_cubic(clamp((t - 0.14) / 0.35))
            a = int(255 * clamp(t / 0.14) * exit_alpha)

            tfont = _load_font(int(font_px * 0.54), bold=True)
            sfont = _load_font(int(font_px * 0.34), bold=False)
            tw, th = _text_size(draw, title, tfont)
            sw, sh = _text_size(draw, subtitle, sfont) if subtitle else (0, 0)
            box_w = int((max(tw, sw) + 64 * scale_unit) * clamp(txt_p, 0.05, 1.0))
            box_h = int(th + (sh + 12 if subtitle else 0) + 34 * scale_unit)
            bx = int(w * 0.06)
            by = int(h * 0.80 - box_h * 0.5)

            draw.rounded_rectangle((bx, by, bx + box_w, by + box_h), radius=int(12 * scale_unit), fill=(*bg_rgb, int(a * 0.86)))
            stripe_h = int(box_h * clamp(bar_p, 0.0, 1.0))
            stripe_w = max(8, int(11 * scale_unit))
            draw.rounded_rectangle((bx, by + (box_h - stripe_h) // 2, bx + stripe_w, by + (box_h + stripe_h) // 2), radius=4, fill=(*acc_rgb, a))

            if txt_p > 0.15:
                slide_x = bx + stripe_w + int(18 * scale_unit) - int((1.0 - txt_p) * 30 * scale_unit)
                ta = int(a * txt_p)
                draw.text((slide_x, by + int(14 * scale_unit)), title, font=tfont, fill=(*prim_rgb, ta))
                if subtitle:
                    draw.text((slide_x, by + th + int(22 * scale_unit)), subtitle, font=sfont, fill=(*acc_rgb, ta))
            return img

        if graphic_type == "logo_reveal":
            if psys:
                psys.draw(img, t, global_alpha=exit_alpha)
            sp = spring_value(t, stiffness=210.0, damping=15.0)
            ring_p = clamp(t / 0.65)
            if ring_p < 1.0:
                rr = int((60 + 260 * ease_out_expo(ring_p)) * scale_unit)
                draw.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(*acc_rgb, int(210 * (1.0 - ring_p) * exit_alpha)), width=max(3, int(10 * scale_unit)))

            target_sz = max(32, int(280 * scale_unit * clamp(sp, 0.1, 1.15)))
            a = int(255 * clamp(t / 0.18) * exit_alpha)
            if logo_img is not None:
                scaled = logo_img.resize((target_sz, target_sz), Image.Resampling.LANCZOS)
                r, g, b, al = scaled.split()
                al = al.point(lambda p: int(p * (a / 255.0)))
                scaled = Image.merge("RGBA", (r, g, b, al))
                img.alpha_composite(scaled, (int(cx - target_sz * 0.5), int(cy - target_sz * 0.5)))
            else:
                # Procedural emblem fallback when no PNG logo supplied
                half = target_sz // 2
                draw.rounded_rectangle((cx - half, cy - half, cx + half, cy + half), radius=int(42 * scale_unit), fill=(*acc_rgb, a), outline=(*prim_rgb, a), width=6)
                lfont = _load_font(int(target_sz * 0.35), bold=True)
                initials = "".join(word[0].upper() for word in title.split()[:2]) or "AI"
                iw, ih = _text_size(draw, initials, lfont)
                draw.text((cx - iw * 0.5, cy - ih * 0.5 - 4), initials, font=lfont, fill=(10, 14, 24, a))

            if title and t > 0.35:
                tp = ease_out_cubic(clamp((t - 0.35) / 0.35))
                tfont = _load_font(int(font_px * 0.55), bold=True)
                tw, th = _text_size(draw, title, tfont)
                draw.text((cx - tw * 0.5, cy + target_sz * 0.5 + int(26 * scale_unit)), title, font=tfont, fill=(*prim_rgb, int(a * tp)))
            return add_glow(img, radius=8.0 * scale_unit, opacity=0.45)

        return img
