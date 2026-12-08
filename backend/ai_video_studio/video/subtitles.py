"""SRT, WebVTT, and styled ASS subtitle generators with viral TikTok/Reels word-highlight presets."""

from __future__ import annotations

from pathlib import Path

from ..core.models import SubtitleCue, SubtitlePreset, SubtitleStyle

POWER_WORDS = {
    "epic", "épico", "epico", "clutch", "victoria", "victory", "perfect", "timing",
    "win", "ganamos", "ganadas", "coronada", "boss", "jefe", "kill", "charge",
    "secreto", "secret", "imposible", "increible", "increíble", "mejor", "best",
    "pro", "nunca", "never", "siempre", "always", "cuidado", "mira", "míralo",
    "bien", "wow", "brutal", "insane", "free", "gratis", "truco", "clave", "tip",
}

SUBTITLE_PRESETS: dict[SubtitlePreset, dict] = {
    "hormozi_pop": {
        "font_name": "Segoe UI",
        "font_size": 76,
        "primary_color": "#FFFFFF",
        "highlight_color": "#FACC15",
        "emphasis_color": "#22C55E",
        "outline_color": "#000000",
        "back_color": "#000000",
        "outline_width": 6,
        "shadow": 4,
        "alignment": 2,
        "margin_v": 340,
        "uppercase": True,
        "max_words_per_line": 3,
        "burn_in": True,
        "keyword_emphasis": True,
        "bounce_animation": True,
    },
    "gaming_neon": {
        "font_name": "Segoe UI",
        "font_size": 72,
        "primary_color": "#F8FAFC",
        "highlight_color": "#38BDF8",
        "emphasis_color": "#F97316",
        "outline_color": "#090D16",
        "back_color": "#000000",
        "outline_width": 6,
        "shadow": 3,
        "alignment": 2,
        "margin_v": 340,
        "uppercase": True,
        "max_words_per_line": 3,
        "burn_in": True,
        "keyword_emphasis": True,
        "bounce_animation": True,
    },
    "mrbeast_impact": {
        "font_name": "Segoe UI",
        "font_size": 80,
        "primary_color": "#FFFFFF",
        "highlight_color": "#FDE047",
        "emphasis_color": "#EF4444",
        "outline_color": "#000000",
        "back_color": "#000000",
        "outline_width": 7,
        "shadow": 4,
        "alignment": 5,
        "margin_v": 220,
        "uppercase": True,
        "max_words_per_line": 2,
        "burn_in": True,
        "keyword_emphasis": True,
        "bounce_animation": True,
    },
    "iman_clean": {
        "font_name": "Segoe UI",
        "font_size": 52,
        "primary_color": "#F8FAFC",
        "highlight_color": "#E2E8F0",
        "emphasis_color": "#A5B4FC",
        "outline_color": "#0F172A",
        "back_color": "#000000",
        "outline_width": 2,
        "shadow": 3,
        "alignment": 2,
        "margin_v": 260,
        "uppercase": False,
        "max_words_per_line": 5,
        "burn_in": True,
        "keyword_emphasis": True,
        "bounce_animation": False,
    },
    "tiktok_bold": {
        "font_name": "Segoe UI",
        "font_size": 68,
        "primary_color": "#FFFFFF",
        "highlight_color": "#FACC15",
        "emphasis_color": "#22C55E",
        "outline_color": "#000000",
        "back_color": "#000000",
        "outline_width": 5,
        "shadow": 3,
        "alignment": 2,
        "margin_v": 280,
        "uppercase": True,
        "max_words_per_line": 3,
        "burn_in": True,
        "keyword_emphasis": True,
        "bounce_animation": True,
    },
    "karaoke_highlight": {
        "font_name": "Segoe UI",
        "font_size": 70,
        "primary_color": "#FFFFFF",
        "highlight_color": "#38BDF8",
        "outline_color": "#0F172A",
        "back_color": "#000000",
        "outline_width": 6,
        "shadow": 3,
        "alignment": 5,
        "margin_v": 140,
        "uppercase": True,
        "max_words_per_line": 3,
        "burn_in": True,
    },
    "youtube_clean": {
        "font_name": "Segoe UI",
        "font_size": 46,
        "primary_color": "#FFFFFF",
        "highlight_color": "#FDE047",
        "outline_color": "#000000",
        "back_color": "#111827",
        "outline_width": 3,
        "shadow": 2,
        "alignment": 2,
        "margin_v": 64,
        "uppercase": False,
        "max_words_per_line": 7,
        "burn_in": True,
    },
    "instagram_modern": {
        "font_name": "Segoe UI",
        "font_size": 62,
        "primary_color": "#F8FAFC",
        "highlight_color": "#F472B6",
        "outline_color": "#0F172A",
        "back_color": "#0F172A",
        "outline_width": 4,
        "shadow": 2,
        "alignment": 2,
        "margin_v": 280,
        "uppercase": False,
        "max_words_per_line": 4,
        "burn_in": True,
    },
    "cinematic_minimal": {
        "font_name": "Segoe UI",
        "font_size": 38,
        "primary_color": "#F1F5F9",
        "highlight_color": "#FFFFFF",
        "outline_color": "#000000",
        "back_color": "#000000",
        "outline_width": 2,
        "shadow": 1,
        "alignment": 2,
        "margin_v": 52,
        "uppercase": False,
        "max_words_per_line": 9,
        "burn_in": True,
    },
    "custom": {},
}


def get_subtitle_preset(preset: SubtitlePreset) -> SubtitleStyle:
    data = dict(SUBTITLE_PRESETS.get(preset, {}))
    data["preset"] = preset
    return SubtitleStyle.model_validate(data)


def _fmt_srt_time(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _fmt_vtt_time(sec: float) -> str:
    return _fmt_srt_time(sec).replace(",", ".")


def _fmt_ass_time(sec: float) -> str:
    cs = int(round(max(0.0, sec) * 100))
    h, rem = divmod(cs, 360_000)
    m, rem = divmod(rem, 6_000)
    s, cs = divmod(rem, 100)
    return f"{h:d}:{m:02d}:{s:02d}.{cs:02d}"


def _hex_to_ass_bgr(hex_color: str, alpha_hex: str = "00") -> str:
    """ASS uses &HAABBGGRR (alpha 00=opaque, FF=transparent)."""
    c = hex_color.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    if len(c) != 6:
        c = "FFFFFF"
    r, g, b = c[0:2], c[2:4], c[4:6]
    return f"&H{alpha_hex}{b}{g}{r}".upper()


def _escape_ass(text: str) -> str:
    return text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}").replace("\n", r"\N")


def export_srt(cues: list[SubtitleCue], output_path: str | Path) -> Path:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    blocks: list[str] = []
    for i, cue in enumerate(sorted(cues, key=lambda c: c.start), start=1):
        blocks.append(f"{i}\n{_fmt_srt_time(cue.start)} --> {_fmt_srt_time(cue.end)}\n{cue.text.strip()}\n")
    out.write_text("\n".join(blocks), encoding="utf-8")
    return out


def export_vtt(cues: list[SubtitleCue], output_path: str | Path) -> Path:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = ["WEBVTT", ""]
    for cue in sorted(cues, key=lambda c: c.start):
        lines.append(f"{_fmt_vtt_time(cue.start)} --> {_fmt_vtt_time(cue.end)}")
        lines.append(cue.text.strip())
        lines.append("")
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def export_ass(
    cues: list[SubtitleCue],
    style: SubtitleStyle,
    canvas_width: int,
    canvas_height: int,
    output_path: str | Path,
) -> Path:
    """Generate a styled ASS file with optional word-by-word karaoke highlighting."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    # Scale margin/font gracefully between 16:9 and 9:16
    is_vertical = canvas_height > canvas_width
    scale = min(canvas_width, canvas_height) / 1080.0
    font_size = max(20, int(style.font_size * max(0.7, scale)))
    if is_vertical:
        font_size = min(font_size, int(canvas_width * 0.062))
    margin_v = max(24, int(style.margin_v * (canvas_height / 1920.0 if is_vertical else canvas_height / 1080.0)))
    margin_lr = max(72, int(canvas_width * 0.085)) if is_vertical else max(48, int(canvas_width * 0.06))

    primary = _hex_to_ass_bgr(style.primary_color, "00")
    highlight = _hex_to_ass_bgr(style.highlight_color, "00")
    emphasis = _hex_to_ass_bgr(getattr(style, "emphasis_color", "#22C55E"), "00")
    outline = _hex_to_ass_bgr(style.outline_color, "00")
    back = _hex_to_ass_bgr(style.back_color, "80")

    header = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {canvas_width}",
        f"PlayResY: {canvas_height}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{style.font_name},{font_size},{primary},{highlight},{outline},{back},"
        f"-1,0,0,0,100,100,0,0,1,{style.outline_width},{style.shadow},{style.alignment},{margin_lr},{margin_lr},{margin_v},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    events: list[str] = []
    use_word_highlight = style.preset in (
        "hormozi_pop",
        "gaming_neon",
        "mrbeast_impact",
        "tiktok_bold",
        "karaoke_highlight",
        "instagram_modern",
    )
    do_bounce = bool(getattr(style, "bounce_animation", True))
    do_emphasis = bool(getattr(style, "keyword_emphasis", True))

    def _is_power_word(raw_word: str) -> bool:
        cleaned = raw_word.strip("¡!¿?.,;:()\"'").lower()
        return cleaned in POWER_WORDS or any(ch.isdigit() for ch in cleaned) or "!" in raw_word

    for cue in sorted(cues, key=lambda c: c.start):
        if use_word_highlight and cue.words:
            chunk_size = min(3, max(1, style.max_words_per_line)) if is_vertical else max(1, style.max_words_per_line)
            max_chars = 22 if is_vertical else 42
            # Build width-safe chunks so long Spanish/English words never clip past horizontal safe zones
            chunks: list[list] = []
            cur_chunk: list = []
            cur_len = 0
            for w in cue.words:
                wlen = len(w.word.strip())
                if cur_chunk and (len(cur_chunk) >= chunk_size or cur_len + 1 + wlen > max_chars):
                    chunks.append(cur_chunk)
                    cur_chunk = [w]
                    cur_len = wlen
                else:
                    cur_chunk.append(w)
                    cur_len = wlen if cur_len == 0 else cur_len + 1 + wlen
            if cur_chunk:
                chunks.append(cur_chunk)
            for chunk in chunks:
                if not chunk:
                    continue
                for active_i, active_word in enumerate(chunk):
                    w_start = active_word.start
                    w_end = max(w_start + 0.08, active_word.end)
                    parts = []
                    for j, w in enumerate(chunk):
                        txt = w.word.strip()
                        is_pw = do_emphasis and _is_power_word(txt)
                        if style.uppercase:
                            txt = txt.upper()
                        txt = _escape_ass(txt)
                        if j == active_i:
                            act_col = emphasis if is_pw else highlight
                            if do_bounce:
                                parts.append(
                                    f"{{\\c{act_col}\\fscx92\\fscy92\\t(0,85,\\fscx115\\fscy115)\\t(85,170,\\fscx105\\fscy105)}}{txt}{{\\c{primary}\\fscx100\\fscy100}}"
                                )
                            else:
                                parts.append(f"{{\\c{act_col}\\fscx108\\fscy108}}{txt}{{\\c{primary}\\fscx100\\fscy100}}")
                        elif is_pw:
                            parts.append(f"{{\\c{emphasis}}}{txt}{{\\c{primary}}}")
                        else:
                            parts.append(txt)
                    line = " ".join(parts)
                    events.append(
                        f"Dialogue: 0,{_fmt_ass_time(w_start)},{_fmt_ass_time(w_end)},Default,,0,0,0,,{line}"
                    )
        else:
            txt = cue.text.strip()
            if style.uppercase:
                txt = txt.upper()
            words = txt.split()
            if len(words) > style.max_words_per_line:
                mid = (len(words) + 1) // 2
                txt = " ".join(words[:mid]) + "\n" + " ".join(words[mid:])
            fade_tag = "{\\fad(120,120)}" if style.preset in ("iman_clean", "cinematic_minimal") else ""
            events.append(
                f"Dialogue: 0,{_fmt_ass_time(cue.start)},{_fmt_ass_time(cue.end)},Default,,0,0,0,,{fade_tag}{_escape_ass(txt)}"
            )

    out.write_text("\n".join(header + events) + "\n", encoding="utf-8")
    return out
