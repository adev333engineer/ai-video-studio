"""High-DPI RGBA graphics renderer (titles, lower-thirds, intros/outros, contact sheets)."""

from __future__ import annotations

import math
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ..config import find_system_font
from ..core.models import TextOverlaySpec
from .probe import extract_frame


def _hex_to_rgba(hex_color: str, alpha: float = 1.0) -> tuple[int, int, int, int]:
    cleaned = hex_color.lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(c * 2 for c in cleaned)
    if len(cleaned) != 6:
        return (255, 255, 255, int(alpha * 255))
    r = int(cleaned[0:2], 16)
    g = int(cleaned[2:4], 16)
    b = int(cleaned[4:6], 16)
    return (r, g, b, max(0, min(255, int(alpha * 255))))


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    font_path = find_system_font(bold=bold)
    if font_path:
        try:
            return ImageFont.truetype(font_path, size=size)
        except Exception:
            pass
    return ImageFont.load_default()


def render_text_overlay_png(
    spec: TextOverlaySpec,
    canvas_width: int,
    canvas_height: int,
    output_path: str | Path,
) -> Path:
    """Render a crisp RGBA PNG graphic matching the target canvas resolution."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    # Scale font relative to 1080p baseline so vertical/4K canvases look balanced
    scale_factor = min(canvas_width, canvas_height) / 1080.0
    font_px = max(18, int(spec.font_size * max(0.65, scale_factor)))
    sub_px = max(16, int(font_px * 0.52))

    title_font = _load_font(font_px, bold=True)
    sub_font = _load_font(sub_px, bold=False)

    is_full_card = spec.style in ("intro_card", "outro_card")
    if is_full_card:
        bg_rgba = _hex_to_rgba(spec.bg_color, 1.0)
        img = Image.new("RGBA", (canvas_width, canvas_height), bg_rgba)
        draw = ImageDraw.Draw(img, "RGBA")
        accent = _hex_to_rgba(spec.accent_color, 0.25)
        accent_solid = _hex_to_rgba(spec.accent_color, 1.0)

        # Subtle stylized studio gradient circles & framing accents
        r1 = int(min(canvas_width, canvas_height) * 0.48)
        draw.ellipse(
            (-r1 // 2, -r1 // 2, r1, r1),
            fill=accent,
        )
        draw.ellipse(
            (canvas_width - r1, canvas_height - r1, canvas_width + r1 // 2, canvas_height + r1 // 2),
            fill=accent,
        )
        # Decorative center card
        pad_x = int(canvas_width * 0.09)
        card_w = canvas_width - 2 * pad_x
        wrap_chars = max(14, int(card_w / max(12, font_px * 0.56)))
        lines = textwrap.wrap(spec.text, width=wrap_chars) or [spec.text]
        sub_lines = textwrap.wrap(spec.subtitle_text, width=int(wrap_chars * 1.5)) if spec.subtitle_text else []

        line_h = int(font_px * 1.24)
        sub_h = int(sub_px * 1.35)
        block_h = len(lines) * line_h + (len(sub_lines) * sub_h + int(font_px * 0.6) if sub_lines else 0)
        start_y = (canvas_height - block_h) // 2

        # Accent bar above title
        bar_w = int(min(canvas_width * 0.22, 220 * max(0.7, scale_factor)))
        bar_h = max(6, int(8 * scale_factor))
        draw.rounded_rectangle(
            ((canvas_width - bar_w) // 2, start_y - bar_h - 24, (canvas_width + bar_w) // 2, start_y - 24),
            radius=bar_h // 2,
            fill=accent_solid,
        )

        text_color = _hex_to_rgba(spec.color, 1.0)
        shadow_color = (0, 0, 0, 150)
        y = start_y
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=title_font)
            tw = bbox[2] - bbox[0]
            tx = (canvas_width - tw) // 2
            draw.text((tx + 3, y + 4), line, font=title_font, fill=shadow_color)
            draw.text((tx, y), line, font=title_font, fill=text_color)
            y += line_h

        if sub_lines:
            y += int(font_px * 0.35)
            sub_col = _hex_to_rgba("#CBD5E1", 0.95)
            for sline in sub_lines:
                bbox = draw.textbbox((0, 0), sline, font=sub_font)
                tw = bbox[2] - bbox[0]
                tx = (canvas_width - tw) // 2
                draw.text((tx, y), sline, font=sub_font, fill=sub_col)
                y += sub_h

        img.save(out, format="PNG")
        return out

    # Transparent overlay canvas
    img = Image.new("RGBA", (canvas_width, canvas_height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    max_w = int(canvas_width * 0.82)
    wrap_chars = max(14, int(max_w / max(12, font_px * 0.56)))
    lines = textwrap.wrap(spec.text, width=wrap_chars) or [spec.text]
    sub_lines = textwrap.wrap(spec.subtitle_text, width=int(wrap_chars * 1.4)) if spec.subtitle_text else []

    widths = [draw.textbbox((0, 0), l, font=title_font)[2] for l in lines]
    if sub_lines:
        widths.extend(draw.textbbox((0, 0), l, font=sub_font)[2] for l in sub_lines)
    content_w = max(widths) if widths else 100
    line_h = int(font_px * 1.2)
    sub_h = int(sub_px * 1.28)
    content_h = len(lines) * line_h + (len(sub_lines) * sub_h + 10 if sub_lines else 0)

    pad_x = int(font_px * 0.55)
    pad_y = int(font_px * 0.36)
    box_w = min(canvas_width - 40, content_w + pad_x * 2)
    box_h = content_h + pad_y * 2

    margin_x = int(canvas_width * 0.05)
    margin_y = int(canvas_height * 0.07)

    pos = spec.position
    if spec.style == "lower_third" and pos == "center":
        pos = "bottom_left"

    if pos == "top":
        bx, by = (canvas_width - box_w) // 2, margin_y
    elif pos == "bottom":
        bx, by = (canvas_width - box_w) // 2, canvas_height - box_h - margin_y
    elif pos == "top_left":
        bx, by = margin_x, margin_y
    elif pos == "top_right":
        bx, by = canvas_width - box_w - margin_x, margin_y
    elif pos == "bottom_left":
        bx, by = margin_x, canvas_height - box_h - margin_y
    elif pos == "bottom_right":
        bx, by = canvas_width - box_w - margin_x, canvas_height - box_h - margin_y
    elif pos == "custom":
        bx = int(spec.x * canvas_width - box_w / 2)
        by = int(spec.y * canvas_height - box_h / 2)
        bx = max(10, min(canvas_width - box_w - 10, bx))
        by = max(10, min(canvas_height - box_h - 10, by))
    else:  # center
        bx, by = (canvas_width - box_w) // 2, (canvas_height - box_h) // 2

    if spec.bg_opacity > 0.01 and spec.style != "watermark":
        bg_col = _hex_to_rgba(spec.bg_color, spec.bg_opacity)
        radius = max(10, int(18 * scale_factor))
        draw.rounded_rectangle((bx, by, bx + box_w, by + box_h), radius=radius, fill=bg_col)
        if spec.style in ("lower_third", "callout", "badge"):
            accent_col = _hex_to_rgba(spec.accent_color, 1.0)
            stripe_w = max(6, int(10 * scale_factor))
            draw.rounded_rectangle((bx, by, bx + stripe_w, by + box_h), radius=radius // 2, fill=accent_col)

    text_alpha = 0.55 if spec.style == "watermark" else 1.0
    text_col = _hex_to_rgba(spec.color, text_alpha)
    shadow_col = (0, 0, 0, int(180 * text_alpha))

    y = by + pad_y
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=title_font)
        tw = bbox[2] - bbox[0]
        if spec.style == "lower_third":
            tx = bx + pad_x + 8
        else:
            tx = bx + (box_w - tw) // 2
        draw.text((tx + 2, y + 3), line, font=title_font, fill=shadow_col)
        draw.text((tx, y), line, font=title_font, fill=text_col)
        y += line_h

    if sub_lines:
        y += 6
        sub_col = _hex_to_rgba("#E2E8F0", 0.92)
        for sline in sub_lines:
            bbox = draw.textbbox((0, 0), sline, font=sub_font)
            tw = bbox[2] - bbox[0]
            tx = bx + pad_x + 8 if spec.style == "lower_third" else bx + (box_w - tw) // 2
            draw.text((tx, y), sline, font=sub_font, fill=sub_col)
            y += sub_h

    img.save(out, format="PNG")
    return out


def generate_storyboard_sheet(
    video_path: str | Path,
    duration: float,
    output_path: str | Path,
    num_frames: int = 9,
    cols: int = 3,
    tile_width: int = 384,
) -> Path:
    """Create a timestamped visual contact sheet so Antigravity can visually inspect any video."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = out.parent / f"_sb_{out.stem}"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    count = max(1, min(num_frames, 24))
    dur = max(0.5, duration)
    timestamps = [round((i + 0.5) * dur / count, 2) for i in range(count)]

    tiles: list[tuple[float, Image.Image]] = []
    for i, ts in enumerate(timestamps):
        frame_file = tmp_dir / f"f_{i:02d}.jpg"
        try:
            extract_frame(video_path, ts, frame_file, width=tile_width)
            with Image.open(frame_file) as im:
                tiles.append((ts, im.convert("RGB")))
        except Exception:
            continue

    # Clean up temp frames
    for f in tmp_dir.glob("*"):
        try:
            f.unlink()
        except OSError:
            pass
    try:
        tmp_dir.rmdir()
    except OSError:
        pass

    if not tiles:
        raise RuntimeError(f"Could not extract any frames for storyboard from {video_path}")

    tw, th = tiles[0][1].size
    rows = math.ceil(len(tiles) / cols)
    pad = 10
    header_h = 34
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * th + (rows + 1) * pad + header_h), (15, 23, 42))
    draw = ImageDraw.Draw(sheet)
    font = _load_font(18, bold=True)
    draw.text((pad, 8), f"Storyboard: {Path(video_path).name} ({dur:.2f}s)", font=font, fill=(241, 245, 249))

    for idx, (ts, tile) in enumerate(tiles):
        r, c = divmod(idx, cols)
        x = pad + c * (tw + pad)
        y = header_h + pad + r * (th + pad)
        sheet.paste(tile.resize((tw, th)), (x, y))
        label = f"{ts:.2f}s"
        draw.rectangle((x + 6, y + 6, x + 92, y + 32), fill=(15, 23, 42))
        draw.text((x + 12, y + 9), label, font=font, fill=(250, 204, 21))

    sheet.save(out, format="PNG")
    return out
