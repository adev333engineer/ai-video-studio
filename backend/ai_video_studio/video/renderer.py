"""Deterministic multi-track FFmpeg filter_complex compiler and hardware-accelerated renderer."""

from __future__ import annotations

import math
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from ..config import find_ffmpeg, get_hardware_capabilities
from ..core.models import (
    Clip,
    ColorGrade,
    Project,
    ReframeMode,
    SubtitleCue,
    SubtitleStyle,
    Track,
)
from .graphics import render_text_overlay_png
from .probe import verify_export_integrity
from .subtitles import export_ass

COLOR_PRESET_MAP: dict[str, dict[str, float]] = {
    "none": {},
    "cinematic": {"contrast": 1.12, "saturation": 0.92, "gamma": 0.96, "temperature": -0.06},
    "cinematic_teal_orange": {"contrast": 1.16, "saturation": 1.08, "gamma": 0.95, "temperature": 0.14},
    "noir_contrast": {"contrast": 1.32, "saturation": 0.12, "gamma": 0.92, "brightness": -0.04},
    "golden_hour": {"contrast": 1.08, "saturation": 1.18, "gamma": 1.02, "temperature": 0.34, "brightness": 0.03},
    "cyberpunk_neon": {"contrast": 1.22, "saturation": 1.42, "gamma": 0.94, "temperature": -0.28},
    "vintage_35mm": {"contrast": 0.95, "saturation": 0.78, "gamma": 1.08, "temperature": 0.22},
    "vibrant": {"contrast": 1.10, "saturation": 1.32, "brightness": 0.02},
    "warm": {"saturation": 1.08, "temperature": 0.25, "brightness": 0.02},
    "cool": {"saturation": 0.98, "temperature": -0.25, "contrast": 1.05},
    "bw": {"saturation": 0.0, "contrast": 1.18},
    "vintage": {"contrast": 0.94, "saturation": 0.72, "gamma": 1.06, "temperature": 0.18},
    "gaming_hdr": {"contrast": 1.16, "saturation": 1.28, "gamma": 0.95, "brightness": 0.02},
}

VALID_XFADES = {
    "fade",
    "dissolve",
    "wipeleft",
    "wiperight",
    "wipeup",
    "wipedown",
    "slideleft",
    "slideright",
    "circleopen",
    "circleclose",
    "smoothleft",
    "smoothright",
    "zoomin",
    "pixelize",
    "fadeblack",
    "fadewhite",
}


@dataclass
class RenderOptions:
    output_path: Path
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    video_codec: str = "h264"
    audio_codec: str = "aac"
    video_bitrate: str | None = "12M"
    audio_bitrate: str = "192k"
    crf: int = 18
    preset: str = "medium"
    pixel_format: str = "yuv420p"
    reframe_mode: ReframeMode | None = None
    burn_subtitles: bool | None = None
    subtitle_style: SubtitleStyle | None = None
    use_hw_accel: bool = True
    start_time: float | None = None
    end_time: float | None = None
    master_normalize: bool | None = None
    target_lufs: float = -14.0
    verify_output: bool = True
    progress_callback: Callable[[float, str], None] | None = None


@dataclass
class RenderResult:
    ok: bool
    output_path: str
    duration: float
    render_seconds: float
    encoder_used: str
    ffmpeg_command: list[str] = field(default_factory=list)
    integrity: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    error: str = ""


def _escape_ffmpeg_filter_path(path: Path) -> str:
    """Escape Windows/POSIX file paths safely for FFmpeg filter arguments (ass=filename='...')."""
    s = str(path.resolve()).replace("\\", "/")
    s = s.replace(":", r"\:").replace("'", r"\'")
    return s


def _build_atempo_chain(speed: float) -> str:
    """Build chained FFmpeg atempo filters supporting speeds from 0.25x to 8.0x cleanly."""
    if abs(speed - 1.0) < 1e-4:
        return ""
    stages: list[str] = []
    remaining = float(speed)
    while remaining > 2.0:
        stages.append("atempo=2.0")
        remaining /= 2.0
    while remaining < 0.5:
        stages.append("atempo=0.5")
        remaining /= 0.5
    stages.append(f"atempo={remaining:.5f}")
    return ",".join(stages)


def _build_color_filters(cg: ColorGrade) -> list[str]:
    preset_vals = COLOR_PRESET_MAP.get(cg.preset, {})
    brightness = max(-1.0, min(1.0, cg.brightness + preset_vals.get("brightness", 0.0)))
    contrast = max(0.0, min(3.0, cg.contrast * preset_vals.get("contrast", 1.0)))
    saturation = max(0.0, min(3.0, cg.saturation * preset_vals.get("saturation", 1.0)))
    gamma = max(0.1, min(5.0, cg.gamma * preset_vals.get("gamma", 1.0)))
    temperature = max(-1.0, min(1.0, cg.temperature + preset_vals.get("temperature", 0.0)))

    filters: list[str] = []
    if (
        abs(brightness) > 1e-3
        or abs(contrast - 1.0) > 1e-3
        or abs(saturation - 1.0) > 1e-3
        or abs(gamma - 1.0) > 1e-3
    ):
        filters.append(
            f"eq=brightness={brightness:.3f}:contrast={contrast:.3f}:saturation={saturation:.3f}:gamma={gamma:.3f}"
        )
    if abs(cg.hue) > 0.1:
        filters.append(f"hue=h={cg.hue:.2f}")
    if abs(temperature) > 1e-3:
        rs = max(-0.5, min(0.5, temperature * 0.35))
        bs = max(-0.5, min(0.5, -temperature * 0.35))
        filters.append(f"colorbalance=rs={rs:.3f}:rm={rs * 0.7:.3f}:bs={bs:.3f}:bm={bs * 0.7:.3f}")
    return filters


def _build_effect_filters(clip: Clip, clip_dur: float, w: int = 1920, h: int = 1080) -> list[str]:
    filters: list[str] = []
    for fx in clip.effects:
        i = fx.intensity
        p = fx.params or {}
        if fx.type == "blur":
            radius = max(1, int(2 + i * 16))
            filters.append(f"boxblur={radius}:2")
        elif fx.type == "sharpen":
            amt = round(0.5 + i * 2.0, 2)
            filters.append(f"unsharp=5:5:{amt}:5:5:0.0")
        elif fx.type == "vignette":
            angle = round(0.2 + i * 0.9, 3)
            filters.append(f"vignette=angle={angle}")
        elif fx.type == "grain":
            strength = max(2, int(4 + i * 24))
            filters.append(f"noise=alls={strength}:allf=t+u")
        elif fx.type == "grayscale":
            filters.append("hue=s=0")
        elif fx.type == "sepia":
            filters.append(
                "colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131"
            )
        elif fx.type == "negate":
            filters.append("negate")
        elif fx.type == "mirror":
            filters.append("hflip")
        elif fx.type == "edge_glow":
            amt = round(1.0 + i * 2.5, 2)
            filters.append(f"unsharp=7:7:{amt}:7:7:0.4,eq=contrast=1.1:saturation=1.18")
        elif fx.type == "fade_in":
            d = min(clip_dur * 0.5, max(0.15, i * 2.0))
            filters.append(f"fade=t=in:st=0:d={d:.3f}")
        elif fx.type == "fade_out":
            d = min(clip_dur * 0.5, max(0.15, i * 2.0))
            st = max(0.0, clip_dur - d)
            filters.append(f"fade=t=out:st={st:.3f}:d={d:.3f}")
        elif fx.type == "camera_shake":
            s = max(0.0, float(p.get("start", 0.0)))
            e = min(clip_dur, float(p.get("end", clip_dur)))
            amp = max(4, int(8 + i * 26))
            pad_w = w + (amp * 2 + 8)
            pad_h = h + (amp * 2 + 8)
            pad_w += pad_w % 2
            pad_h += pad_h % 2
            freq = float(p.get("freq", 48.0))
            filters.append(f"scale={pad_w}:{pad_h}")
            filters.append(
                f"crop={w}:{h}:x='(iw-{w})/2+{amp}*sin(t*{freq:.1f})*between(t,{s:.3f},{e:.3f})':"
                f"y='(ih-{h})/2+{amp}*cos(t*{freq * 1.18:.1f})*between(t,{s:.3f},{e:.3f})'"
            )
        elif fx.type == "glitch":
            shift = max(4, int(6 + i * 22))
            if "start" in p or "end" in p:
                s = max(0.0, float(p.get("start", 0.0)))
                e = min(clip_dur, float(p.get("end", min(clip_dur, s + 0.35))))
                en = f"between(t,{s:.3f},{e:.3f})"
            else:
                en = "lt(mod(t,2.0),0.18)"
            filters.append(f"rgbashift=rh={shift}:bv={-shift}:gh={-shift // 2}:enable='{en}'")
        elif fx.type == "impact_flash":
            s = max(0.0, float(p.get("start", 0.0)))
            e = min(clip_dur, float(p.get("end", min(clip_dur, s + 0.18))))
            b_boost = round(0.18 + i * 0.26, 3)
            filters.append(f"eq=brightness={b_boost}:saturation=1.42:enable='between(t,{s:.3f},{e:.3f})'")
        elif fx.type == "cinematic_bars":
            bar_h = max(8, int(round(h * (0.08 + i * 0.05))))
            filters.append(
                f"drawbox=x=0:y=0:w=iw:h={bar_h}:color=black:t=fill,"
                f"drawbox=x=0:y=ih-{bar_h}:w=iw:h={bar_h}:color=black:t=fill"
            )
        elif fx.type == "bloom_glow":
            amt = round(0.6 + i * 1.0, 2)
            filters.append(f"eq=contrast=1.08:saturation=1.12,unsharp=7:7:{amt}:7:7:0.3")
        elif fx.type == "chromatic_aberration":
            px = max(2, int(2 + i * 8))
            filters.append(f"rgbashift=rh={px}:bh={-px}")
    return filters


def _build_piecewise_x_expr(keyframes: list[dict[str, float]], target_w: int) -> str:
    """Build a safe, nested FFmpeg piecewise-linear expression for horizontal smart-reframe tracking."""
    if not keyframes:
        return f"(iw-{target_w})/2"
    pts = sorted(keyframes, key=lambda k: k.get("time", 0.0))
    # Cap keyframe count to keep filter expression fast and well under FFmpeg limits
    if len(pts) > 24:
        step = len(pts) / 24.0
        pts = [pts[int(i * step)] for i in range(24)]
    if len(pts) == 1:
        cx = max(0.0, min(1.0, pts[0].get("center_x", 0.5)))
        return f"max(0,min(iw-{target_w},iw*{cx:.4f}-{target_w}/2))"

    # Build backward nested if(lt(t, t_{k+1}), lerp, ...)
    last_cx = max(0.0, min(1.0, pts[-1].get("center_x", 0.5)))
    expr = f"{last_cx:.4f}"
    for idx in range(len(pts) - 2, -1, -1):
        t0 = float(pts[idx].get("time", 0.0))
        t1 = float(pts[idx + 1].get("time", t0 + 0.5))
        c0 = max(0.0, min(1.0, float(pts[idx].get("center_x", 0.5))))
        c1 = max(0.0, min(1.0, float(pts[idx + 1].get("center_x", 0.5))))
        dt = max(0.01, t1 - t0)
        lerp = f"({c0:.4f}+({c1 - c0:.4f})*min(1,max(0,(t-{t0:.3f})/{dt:.3f})))"
        expr = f"if(lt(t,{t1:.3f}),{lerp},{expr})"
    return f"max(0,min(iw-{target_w},iw*({expr})-{target_w}/2))"


def _build_animation_filters(
    clip: Clip,
    clip_dur: float,
    w: int,
    h: int,
) -> list[str]:
    anim = clip.animation
    if anim.type in ("none", "smart_reframe") or anim.intensity <= 0.001:
        return []
    dur = max(0.2, clip_dur)
    amp = max(0.04, min(0.45, anim.intensity))
    big_w = int(round(w * (1.0 + amp) / 2.0) * 2)
    big_h = int(round(h * (1.0 + amp) / 2.0) * 2)
    dx = max(2, big_w - w)
    dy = max(2, big_h - h)

    if anim.type == "zoom_in":
        return [
            f"scale=w='trunc(({w}*(1+{amp:.3f}*min(1,t/{dur:.3f})))/2)*2':h=-2:eval=frame",
            f"crop={w}:{h}:(iw-{w})/2:(ih-{h})/2",
        ]
    if anim.type == "zoom_out":
        return [
            f"scale=w='trunc(({w}*(1+{amp:.3f}*(1-min(1,t/{dur:.3f}))))/2)*2':h=-2:eval=frame",
            f"crop={w}:{h}:(iw-{w})/2:(ih-{h})/2",
        ]
    if anim.type == "punch_in":
        # Quick 1.15x punch-in jump for emphasis
        pw = int(round(w * (1.0 + amp) / 2.0) * 2)
        ph = int(round(h * (1.0 + amp) / 2.0) * 2)
        return [f"scale={pw}:{ph}", f"crop={w}:{h}:(iw-{w})/2:(ih-{h})/2"]
    if anim.type == "pan_left":
        return [
            f"scale={big_w}:{big_h}",
            f"crop={w}:{h}:x='{dx}*(1-min(1,t/{dur:.3f}))':y='{dy // 2}'",
        ]
    if anim.type == "pan_right":
        return [
            f"scale={big_w}:{big_h}",
            f"crop={w}:{h}:x='{dx}*min(1,t/{dur:.3f})':y='{dy // 2}'",
        ]
    if anim.type == "pan_up":
        return [
            f"scale={big_w}:{big_h}",
            f"crop={w}:{h}:x='{dx // 2}':y='{dy}*(1-min(1,t/{dur:.3f}))'",
        ]
    if anim.type == "pan_down":
        return [
            f"scale={big_w}:{big_h}",
            f"crop={w}:{h}:x='{dx // 2}':y='{dy}*min(1,t/{dur:.3f})'",
        ]
    if anim.type == "ken_burns":
        return [
            f"scale=w='trunc(({w}*(1+{amp:.3f}*min(1,t/{dur:.3f})))/2)*2':h=-2:eval=frame",
            f"crop={w}:{h}:x='(iw-{w})*0.5+min((iw-{w})*0.4,(iw-{w})*0.35*min(1,t/{dur:.3f}))':y='(ih-{h})/2'",
        ]
    return []


class TimelineRenderer:
    """Compiles a Project timeline into a deterministic FFmpeg filter_complex graph and executes it."""

    def render(self, project: Project, options: RenderOptions) -> RenderResult:
        t0 = time.perf_counter()
        ffmpeg = find_ffmpeg()
        caps = get_hardware_capabilities()

        w = int(options.width or project.settings.width)
        h = int(options.height or project.settings.height)
        # Ensure even dimensions for H.264/yuv420p
        w = w - (w % 2)
        h = h - (h % 2)
        fps = float(options.fps or project.settings.fps or 30.0)
        reframe_mode: ReframeMode = options.reframe_mode or project.settings.reframe_mode
        burn_subtitles = (
            options.burn_subtitles
            if options.burn_subtitles is not None
            else project.subtitle_style.burn_in
        )
        sub_style = options.subtitle_style or project.subtitle_style
        master_norm = (
            options.master_normalize
            if options.master_normalize is not None
            else project.settings.master_normalize
        )

        total_dur = project.total_duration
        range_start = max(0.0, options.start_time or 0.0)
        range_end = min(total_dur, options.end_time) if options.end_time is not None else total_dur
        render_dur = round(range_end - range_start, 4)
        if render_dur <= 0.05:
            return RenderResult(
                ok=False,
                output_path=str(options.output_path),
                duration=0.0,
                render_seconds=0.0,
                encoder_used="",
                error="Timeline duration in requested export range is empty (<= 0.05s).",
            )

        out_path = Path(options.output_path).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        warnings: list[str] = []

        with tempfile.TemporaryDirectory(prefix="aivs_render_") as tmp:
            tmp_dir = Path(tmp)
            input_args: list[str] = []
            filter_lines: list[str] = []
            input_idx = 0

            bg_hex = project.settings.background_color.lstrip("#")
            if len(bg_hex) != 6:
                bg_hex = "000000"
            filter_lines.append(
                f"color=c=0x{bg_hex}:s={w}x{h}:r={fps:.3f}:d={render_dur:.4f},format=yuv420p,setsar=1[v_base_0]"
            )
            current_v = "v_base_0"
            v_stage = 0

            # Determine audio solo status
            any_solo = any(tr.solo for tr in project.tracks if tr.visible)
            speech_audio_labels: list[str] = []
            music_audio_labels: list[str] = []

            visual_tracks = [
                tr
                for tr in sorted(project.tracks, key=lambda t: t.index)
                if tr.visible and tr.track_type in ("video", "overlay")
            ]
            audio_tracks = [
                tr
                for tr in sorted(project.tracks, key=lambda t: t.index)
                if tr.visible and tr.track_type == "audio"
            ]

            def _slice_clip_to_range(clip: Clip) -> tuple[float, float, float, float] | None:
                """Return (local_timeline_start, clip_render_dur, eff_src_start, eff_src_dur) or None."""
                if not clip.enabled:
                    return None
                if clip.timeline_end <= range_start + 0.01 or clip.timeline_start >= range_end - 0.01:
                    return None
                eff_tl_start = max(clip.timeline_start, range_start)
                eff_tl_end = min(clip.timeline_end, range_end)
                eff_dur = round(eff_tl_end - eff_tl_start, 4)
                if eff_dur < 0.04:
                    return None
                trim_head_tl = eff_tl_start - clip.timeline_start
                eff_src_start = round(clip.source_start + trim_head_tl * clip.speed, 4)
                eff_src_dur = round(eff_dur * clip.speed, 4)
                local_tl_start = round(eff_tl_start - range_start, 4)
                return local_tl_start, eff_dur, eff_src_start, eff_src_dur

            # ------------------------------------------------------------------
            # Build Visual Tracks (V1, V2, Overlays)
            # ------------------------------------------------------------------
            for tr_idx, track in enumerate(visual_tracks):
                is_overlay_track = track.track_type == "overlay" or tr_idx > 0
                track_audio_enabled = (not track.muted) and (not any_solo or track.solo)

                prepared_visuals: list[dict[str, Any]] = []
                for c_idx, clip in enumerate(sorted(track.clips, key=lambda c: c.timeline_start)):
                    sliced = _slice_clip_to_range(clip)
                    if sliced is None:
                        continue
                    local_start, eff_dur, eff_src_start, eff_src_dur = sliced

                    # Prepare media input
                    asset = project.assets.get(clip.asset_id) if clip.asset_id else None
                    is_motion_graphic = clip.motion_graphic is not None or clip.clip_type == "motion_graphic"
                    is_synthetic = (not is_motion_graphic) and (
                        clip.text_overlay is not None or clip.clip_type in ("text", "intro", "outro")
                    )

                    if is_motion_graphic:
                        assert clip.motion_graphic is not None
                        mg = clip.motion_graphic
                        cached = Path(mg.rendered_path) if mg.rendered_path else None
                        if cached and cached.exists() and mg.rendered_size == (w, h):
                            mg_file = cached
                        else:
                            from ..motion.generators import MotionGraphicsEngine

                            mg_file = tmp_dir / f"mg_{track.id}_{c_idx}.mov"
                            MotionGraphicsEngine().render(
                                graphic_type=mg.graphic_type,
                                output_path=mg_file,
                                width=w,
                                height=h,
                                fps=min(fps, 30.0) if (w * h > 1920 * 1080) else fps,
                                duration=clip.duration,
                                title=mg.title,
                                subtitle=mg.subtitle,
                                primary_color=mg.primary_color,
                                accent_color=mg.accent_color,
                                bg_color=mg.bg_color,
                                font_size=mg.font_size,
                                position=mg.position,
                                x=mg.x,
                                y=mg.y,
                                intensity=mg.intensity,
                                particles=mg.particles,
                                seed=mg.seed,
                                params=mg.params,
                            )
                        input_args.extend(["-ss", f"{eff_src_start:.4f}", "-t", f"{eff_dur + 0.1:.4f}", "-i", str(mg_file)])
                        cur_in = input_idx
                        input_idx += 1
                        is_rgba_overlay = mg.graphic_type not in ("cinematic_intro", "cinematic_outro")
                    elif is_synthetic:
                        assert clip.text_overlay is not None
                        png_file = tmp_dir / f"gfx_{track.id}_{c_idx}.png"
                        render_text_overlay_png(clip.text_overlay, w, h, png_file)
                        input_args.extend(["-loop", "1", "-t", f"{eff_dur:.4f}", "-i", str(png_file)])
                        cur_in = input_idx
                        input_idx += 1
                        is_rgba_overlay = clip.text_overlay.style not in ("intro_card", "outro_card")
                    elif asset is not None:
                        if asset.media_type == "image":
                            input_args.extend(["-loop", "1", "-t", f"{eff_dur:.4f}", "-i", asset.path])
                        else:
                            # Seek slightly generously for safety, trim precisely in filtergraph
                            input_args.extend(
                                [
                                    "-ss",
                                    f"{eff_src_start:.4f}",
                                    "-t",
                                    f"{eff_src_dur + 0.15:.4f}",
                                    "-i",
                                    asset.path,
                                ]
                            )
                        cur_in = input_idx
                        input_idx += 1
                        is_rgba_overlay = False
                    else:
                        continue

                    lbl = f"vc_{tr_idx}_{c_idx}"
                    chain: list[str] = []

                    if is_motion_graphic:
                        chain.append(f"fps={fps:.3f}")
                        chain.append(f"trim=duration={eff_dur:.4f}")
                        chain.append("setpts=PTS-STARTPTS")
                        chain.append("format=rgba" if is_rgba_overlay else "format=yuv420p")
                        if clip.transform.opacity < 0.995 and is_rgba_overlay:
                            chain.append(f"colorchannelmixer=aa={clip.transform.opacity:.3f}")
                        filter_lines.append(f"[{cur_in}:v]{','.join(chain)}[{lbl}]")
                    elif is_synthetic:
                        chain.append(f"fps={fps:.3f}")
                        chain.append(f"trim=duration={eff_dur:.4f}")
                        chain.append("setpts=PTS-STARTPTS")
                        chain.append("format=rgba")
                        fi = min(eff_dur * 0.4, clip.text_overlay.fade_in) if clip.text_overlay else 0.0
                        fo = min(eff_dur * 0.4, clip.text_overlay.fade_out) if clip.text_overlay else 0.0
                        if fi > 0.01:
                            chain.append(f"fade=t=in:st=0:d={fi:.3f}:alpha=1")
                        if fo > 0.01:
                            chain.append(f"fade=t=out:st={max(0.0, eff_dur - fo):.3f}:d={fo:.3f}:alpha=1")
                        filter_lines.append(f"[{cur_in}:v]{','.join(chain)}[{lbl}]")
                    else:
                        assert asset is not None
                        if asset.media_type == "video" and abs(clip.speed - 1.0) > 1e-4:
                            chain.append(f"setpts=(PTS-STARTPTS)/{clip.speed:.5f}")
                        else:
                            chain.append("setpts=PTS-STARTPTS")
                        chain.append(f"fps={fps:.3f}")
                        chain.append(f"trim=duration={eff_dur:.4f}")
                        chain.append("setpts=PTS-STARTPTS")

                        if clip.crop.enabled:
                            cx = clip.crop.x
                            cy = clip.crop.y
                            cw = max(0.05, min(1.0 - cx, clip.crop.width))
                            ch = max(0.05, min(1.0 - cy, clip.crop.height))
                            chain.append(f"crop=iw*{cw:.4f}:ih*{ch:.4f}:iw*{cx:.4f}:ih*{cy:.4f}")

                        # Determine target fitting / reframing
                        is_pip = is_overlay_track and clip.transform.scale < 0.99
                        eff_reframe = (
                            "smart_reframe"
                            if clip.animation.type == "smart_reframe" and clip.animation.keyframes
                            else reframe_mode
                        )

                        if is_pip:
                            pip_w = max(32, int(round(w * clip.transform.scale / 2.0) * 2))
                            pip_h = max(32, int(round(h * clip.transform.scale / 2.0) * 2))
                            chain.append(f"scale={pip_w}:{pip_h}:force_original_aspect_ratio=decrease")
                            chain.append("setsar=1")
                            filter_lines.append(f"[{cur_in}:v]{','.join(chain)}[{lbl}_fit]")
                            fit_lbl = f"{lbl}_fit"
                        elif eff_reframe == "gameplay_split" and h > w and asset.width > asset.height:
                            # Top 34% zoomed facecam corner (top-right) + bottom 66% gameplay center
                            cam_h = int(round(h * 0.34 / 2.0) * 2)
                            game_h = h - cam_h
                            base_pre = f"{lbl}_pre"
                            filter_lines.append(f"[{cur_in}:v]{','.join(chain)}[{base_pre}]")
                            filter_lines.append(f"[{base_pre}]split=2[{lbl}_c0][{lbl}_g0]")
                            filter_lines.append(
                                f"[{lbl}_c0]crop=iw*0.30:ih*0.36:iw*0.68:ih*0.03,"
                                f"scale={w}:{cam_h}:force_original_aspect_ratio=increase,crop={w}:{cam_h},setsar=1[{lbl}_cam]"
                            )
                            filter_lines.append(
                                f"[{lbl}_g0]scale={w}:{game_h}:force_original_aspect_ratio=increase,"
                                f"crop={w}:{game_h},setsar=1[{lbl}_game]"
                            )
                            filter_lines.append(f"[{lbl}_cam][{lbl}_game]vstack=inputs=2[{lbl}_fit]")
                            fit_lbl = f"{lbl}_fit"
                        elif eff_reframe == "blur_bg" and (
                            asset.width > 0 and asset.height > 0 and abs((asset.width / asset.height) - (w / h)) > 0.2
                        ):
                            base_pre = f"{lbl}_pre"
                            filter_lines.append(f"[{cur_in}:v]{','.join(chain)}[{base_pre}]")
                            filter_lines.append(f"[{base_pre}]split=2[{lbl}_bg0][{lbl}_fg0]")
                            filter_lines.append(
                                f"[{lbl}_bg0]scale={w}:{h}:force_original_aspect_ratio=increase,"
                                f"crop={w}:{h},boxblur=20:5,setsar=1[{lbl}_bg]"
                            )
                            filter_lines.append(
                                f"[{lbl}_fg0]scale={w}:{h}:force_original_aspect_ratio=decrease,setsar=1[{lbl}_fg]"
                            )
                            filter_lines.append(
                                f"[{lbl}_bg][{lbl}_fg]overlay=(W-w)/2:(H-h)/2:shortest=1[{lbl}_fit]"
                            )
                            fit_lbl = f"{lbl}_fit"
                        elif eff_reframe == "smart_reframe" and clip.animation.keyframes:
                            x_expr = _build_piecewise_x_expr(clip.animation.keyframes, w)
                            chain.append(f"scale=-2:{h}:force_original_aspect_ratio=increase")
                            # Guarantee width >= w even for very tall sources
                            chain.append(f"scale='max({w},iw)':'max({h},ih)'")
                            chain.append(f"crop={w}:{h}:x='{x_expr}':y='(ih-{h})/2'")
                            chain.append("setsar=1")
                            filter_lines.append(f"[{cur_in}:v]{','.join(chain)}[{lbl}_fit]")
                            fit_lbl = f"{lbl}_fit"
                        elif eff_reframe == "fill":
                            chain.append(f"scale={w}:{h}:force_original_aspect_ratio=increase")
                            chain.append(f"crop={w}:{h}")
                            chain.append("setsar=1")
                            filter_lines.append(f"[{cur_in}:v]{','.join(chain)}[{lbl}_fit]")
                            fit_lbl = f"{lbl}_fit"
                        else:
                            chain.append(f"scale={w}:{h}:force_original_aspect_ratio=decrease")
                            chain.append(f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x{bg_hex}")
                            chain.append("setsar=1")
                            filter_lines.append(f"[{cur_in}:v]{','.join(chain)}[{lbl}_fit]")
                            fit_lbl = f"{lbl}_fit"

                        post: list[str] = []
                        if not is_pip:
                            post.extend(_build_animation_filters(clip, eff_dur, w, h))
                            if abs(clip.transform.scale - 1.0) > 0.01:
                                sw = max(32, int(round(w * clip.transform.scale / 2.0) * 2))
                                sh = max(32, int(round(h * clip.transform.scale / 2.0) * 2))
                                post.append(f"scale={sw}:{sh}")
                                if clip.transform.scale > 1.0:
                                    post.append(f"crop={w}:{h}:(iw-{w})/2:(ih-{h})/2")
                                else:
                                    post.append(f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x{bg_hex}")

                        post.extend(_build_color_filters(clip.color_grade))
                        post.extend(_build_effect_filters(clip, eff_dur, w=w, h=h))

                        if clip.transform.flip_h:
                            post.append("hflip")
                        if clip.transform.flip_v:
                            post.append("vflip")
                        if abs(clip.transform.rotation) > 0.1:
                            rad = clip.transform.rotation * math.pi / 180.0
                            post.append(f"rotate={rad:.5f}:fillcolor=0x{bg_hex}@0")

                        needs_alpha = is_pip or clip.transform.opacity < 0.995 or abs(clip.transform.rotation) > 0.1
                        if needs_alpha:
                            post.append("format=rgba")
                            if clip.transform.opacity < 0.995:
                                post.append(f"colorchannelmixer=aa={clip.transform.opacity:.3f}")
                            is_rgba_overlay = True
                        else:
                            post.append("format=yuv420p")

                        if post:
                            filter_lines.append(f"[{fit_lbl}]{','.join(post)}[{lbl}]")
                        else:
                            filter_lines.append(f"[{fit_lbl}]copy[{lbl}]")

                    prepared_visuals.append(
                        {
                            "clip": clip,
                            "label": lbl,
                            "start": local_start,
                            "dur": eff_dur,
                            "end": round(local_start + eff_dur, 4),
                            "is_rgba": is_rgba_overlay,
                            "is_pip": (is_overlay_track and not is_synthetic and not is_motion_graphic and clip.transform.scale < 0.99),
                        }
                    )

                    # Extract embedded audio from video clips if present and unmuted
                    if (
                        asset is not None
                        and asset.media_type == "video"
                        and asset.has_audio
                        and track_audio_enabled
                        and not clip.audio.muted
                    ):
                        albl = f"va_{tr_idx}_{c_idx}"
                        achain = self._build_audio_clip_chain(
                            clip=clip,
                            track_volume=track.volume,
                            eff_dur=eff_dur,
                            local_start=local_start,
                            render_dur=render_dur,
                            sample_rate=project.settings.sample_rate,
                        )
                        filter_lines.append(f"[{cur_in}:a]{achain}[{albl}]")
                        if clip.audio.duck_under_speech:
                            music_audio_labels.append(albl)
                        else:
                            speech_audio_labels.append(albl)

                # Composite prepared clips on this visual track onto current_v
                # For opaque full-frame clips on V1 (non-RGBA), group contiguous transitions via xfade!
                idx_p = 0
                while idx_p < len(prepared_visuals):
                    item = prepared_visuals[idx_p]
                    if not item["is_rgba"] and not is_overlay_track:
                        # Group consecutive full-frame clips connected by transitions
                        chain_items = [item]
                        while idx_p + 1 < len(prepared_visuals):
                            nxt = prepared_visuals[idx_p + 1]
                            prev = chain_items[-1]
                            gap = nxt["start"] - prev["end"]
                            has_tr = nxt["clip"].transition_in.type in VALID_XFADES
                            if not nxt["is_rgba"] and (gap < -0.04 or (abs(gap) <= 0.08 and has_tr)):
                                chain_items.append(nxt)
                                idx_p += 1
                            else:
                                break

                        chain_start = chain_items[0]["start"]
                        if len(chain_items) == 1:
                            seg_lbl = chain_items[0]["label"]
                            seg_end = chain_items[0]["end"]
                        else:
                            # Apply xfade chain while preserving exact timeline timing & A/V sync!
                            acc_lbl = f"xf_{tr_idx}_{idx_p}_0"
                            filter_lines.append(
                                f"[{chain_items[0]['label']}]format=yuv420p,settb=1/10000[{acc_lbl}]"
                            )
                            acc_dur = chain_items[0]["dur"]
                            for k in range(1, len(chain_items)):
                                nxt = chain_items[k]
                                tr_spec = nxt["clip"].transition_in
                                tr_name = tr_spec.type if tr_spec.type in VALID_XFADES else "fade"
                                overlap = round(chain_start + acc_dur - nxt["start"], 4)
                                out_xf = f"xf_{tr_idx}_{idx_p}_{k}"
                                nxt_norm = f"xfn_{tr_idx}_{idx_p}_{k}"
                                filter_lines.append(
                                    f"[{nxt['label']}]format=yuv420p,settb=1/10000[{nxt_norm}]"
                                )
                                if overlap >= 0.05:
                                    td = min(tr_spec.duration if tr_spec.type != "none" else overlap, overlap, acc_dur - 0.05, nxt["dur"] - 0.05)
                                    td = max(0.05, td)
                                    offset = max(0.0, acc_dur - td)
                                    filter_lines.append(
                                        f"[{acc_lbl}][{nxt_norm}]xfade=transition={tr_name}:duration={td:.4f}:offset={offset:.4f}[{out_xf}]"
                                    )
                                    acc_dur = round(acc_dur + nxt["dur"] - td, 4)
                                else:
                                    # Zero-drift transition using brief tail clone pad
                                    td = min(tr_spec.duration, acc_dur * 0.45, nxt["dur"] * 0.45)
                                    td = max(0.05, td)
                                    padded_prev = f"xfp_{tr_idx}_{idx_p}_{k}"
                                    filter_lines.append(
                                        f"[{acc_lbl}]tpad=stop_mode=clone:stop_duration={td:.4f},settb=1/10000[{padded_prev}]"
                                    )
                                    filter_lines.append(
                                        f"[{padded_prev}][{nxt_norm}]xfade=transition={tr_name}:duration={td:.4f}:offset={acc_dur:.4f}[{out_xf}]"
                                    )
                                    acc_dur = round(acc_dur + nxt["dur"], 4)
                                acc_lbl = out_xf
                            seg_lbl = acc_lbl
                            seg_end = round(chain_start + acc_dur, 4)

                        shifted = f"vs_{tr_idx}_{idx_p}"
                        v_stage += 1
                        next_v = f"v_base_{v_stage}"
                        filter_lines.append(
                            f"[{seg_lbl}]setpts=PTS-STARTPTS+{chain_start:.4f}/TB[{shifted}]"
                        )
                        ox = int(round(chain_items[0]["clip"].transform.x))
                        oy = int(round(chain_items[0]["clip"].transform.y))
                        filter_lines.append(
                            f"[{current_v}][{shifted}]overlay=x={ox}:y={oy}:eof_action=pass:"
                            f"enable='between(t,{chain_start:.4f},{seg_end:.4f})'[{next_v}]"
                        )
                        current_v = next_v
                    else:
                        shifted = f"vo_{tr_idx}_{idx_p}"
                        v_stage += 1
                        next_v = f"v_base_{v_stage}"
                        filter_lines.append(
                            f"[{item['label']}]setpts=PTS-STARTPTS+{item['start']:.4f}/TB[{shifted}]"
                        )
                        ox_val = int(round(item["clip"].transform.x))
                        oy_val = int(round(item["clip"].transform.y))
                        if item["is_pip"]:
                            ox_expr = f"(W-w)/2+{ox_val}"
                            oy_expr = f"(H-h)/2+{oy_val}"
                        else:
                            ox_expr = str(ox_val)
                            oy_expr = str(oy_val)
                        filter_lines.append(
                            f"[{current_v}][{shifted}]overlay=x={ox_expr}:y={oy_expr}:eof_action=pass:"
                            f"enable='between(t,{item['start']:.4f},{item['end']:.4f})'[{next_v}]"
                        )
                        current_v = next_v
                    idx_p += 1

            # ------------------------------------------------------------------
            # Subtitles (ASS burn-in)
            # ------------------------------------------------------------------
            if burn_subtitles and project.subtitles:
                shifted_cues: list[SubtitleCue] = []
                for cue in project.subtitles:
                    if cue.end <= range_start or cue.start >= range_end:
                        continue
                    ns = max(0.0, cue.start - range_start)
                    ne = min(render_dur, cue.end - range_start)
                    if ne <= ns + 0.04:
                        continue
                    nwords = [
                        wd.model_copy(
                            update={
                                "start": max(0.0, wd.start - range_start),
                                "end": min(render_dur, wd.end - range_start),
                            }
                        )
                        for wd in cue.words
                        if wd.end > range_start and wd.start < range_end
                    ]
                    shifted_cues.append(cue.model_copy(update={"start": ns, "end": ne, "words": nwords}))

                if shifted_cues:
                    ass_path = tmp_dir / "captions.ass"
                    export_ass(shifted_cues, sub_style, w, h, ass_path)
                    escaped_ass = _escape_ffmpeg_filter_path(ass_path)
                    v_stage += 1
                    next_v = f"v_base_{v_stage}"
                    filter_lines.append(f"[{current_v}]ass=filename='{escaped_ass}'[{next_v}]")
                    current_v = next_v

            # Final video output format
            filter_lines.append(f"[{current_v}]format={options.pixel_format}[v_final]")

            # ------------------------------------------------------------------
            # Standalone Audio Tracks (A1, A2, ...)
            # ------------------------------------------------------------------
            for at_idx, track in enumerate(audio_tracks):
                if track.muted or (any_solo and not track.solo):
                    continue
                is_music_track = track.id == "a2" or "music" in track.name.lower() or "bgm" in track.name.lower()
                for c_idx, clip in enumerate(sorted(track.clips, key=lambda c: c.timeline_start)):
                    sliced = _slice_clip_to_range(clip)
                    if sliced is None or clip.audio.muted or not clip.asset_id:
                        continue
                    asset = project.assets.get(clip.asset_id)
                    if asset is None or not asset.has_audio:
                        continue
                    local_start, eff_dur, eff_src_start, eff_src_dur = sliced
                    input_args.extend(
                        [
                            "-ss",
                            f"{eff_src_start:.4f}",
                            "-t",
                            f"{eff_src_dur + 0.15:.4f}",
                            "-i",
                            asset.path,
                        ]
                    )
                    cur_in = input_idx
                    input_idx += 1
                    albl = f"sa_{at_idx}_{c_idx}"
                    achain = self._build_audio_clip_chain(
                        clip=clip,
                        track_volume=track.volume,
                        eff_dur=eff_dur,
                        local_start=local_start,
                        render_dur=render_dur,
                        sample_rate=project.settings.sample_rate,
                    )
                    filter_lines.append(f"[{cur_in}:a]{achain}[{albl}]")
                    should_duck = clip.audio.duck_under_speech or (is_music_track and project.settings.auto_duck_music)
                    if should_duck:
                        music_audio_labels.append(albl)
                    else:
                        speech_audio_labels.append(albl)

            # Mix audio buses + optional automatic sidechain ducking + loudness normalization
            sr = project.settings.sample_rate
            has_real_audio = bool(speech_audio_labels or music_audio_labels)
            if not has_real_audio:
                filter_lines.append(
                    f"anullsrc=channel_layout=stereo:sample_rate={sr},atrim=0:{render_dur:.4f}[a_final]"
                )
            else:
                main_bus_lbl: str | None = None
                music_bus_lbl: str | None = None

                if len(speech_audio_labels) == 1:
                    main_bus_lbl = speech_audio_labels[0]
                elif len(speech_audio_labels) > 1:
                    ins = "".join(f"[{x}]" for x in speech_audio_labels)
                    filter_lines.append(
                        f"{ins}amix=inputs={len(speech_audio_labels)}:duration=longest:dropout_transition=0:normalize=0[a_main_bus]"
                    )
                    main_bus_lbl = "a_main_bus"

                if len(music_audio_labels) == 1:
                    music_bus_lbl = music_audio_labels[0]
                elif len(music_audio_labels) > 1:
                    ins = "".join(f"[{x}]" for x in music_audio_labels)
                    filter_lines.append(
                        f"{ins}amix=inputs={len(music_audio_labels)}:duration=longest:dropout_transition=0:normalize=0[a_music_bus]"
                    )
                    music_bus_lbl = "a_music_bus"

                if main_bus_lbl and music_bus_lbl:
                    filter_lines.append(
                        f"[{main_bus_lbl}]aformat=sample_fmts=fltp:sample_rates={sr}:channel_layouts=stereo,asplit=2[a_sp_out][a_sp_sc]"
                    )
                    filter_lines.append(
                        f"[{music_bus_lbl}]aformat=sample_fmts=fltp:sample_rates={sr}:channel_layouts=stereo[a_mus_fmt]"
                    )
                    filter_lines.append(
                        "[a_mus_fmt][a_sp_sc]sidechaincompress=threshold=0.03:ratio=5:attack=80:release=450:makeup=1[a_mus_duck]"
                    )
                    filter_lines.append(
                        "[a_sp_out][a_mus_duck]amix=inputs=2:duration=longest:dropout_transition=0:normalize=0[a_mix]"
                    )
                    mixed_lbl = "a_mix"
                else:
                    mixed_lbl = main_bus_lbl or music_bus_lbl  # type: ignore[assignment]

                if master_norm:
                    filter_lines.append(
                        f"[{mixed_lbl}]aformat=sample_fmts=fltp:sample_rates={sr}:channel_layouts=stereo,"
                        f"loudnorm=I={options.target_lufs:.1f}:TP=-1.5:LRA=11,"
                        f"aresample={sr},aformat=sample_fmts=fltp:channel_layouts=stereo,atrim=0:{render_dur:.4f}[a_final]"
                    )
                else:
                    filter_lines.append(
                        f"[{mixed_lbl}]aformat=sample_fmts=fltp:sample_rates={sr}:channel_layouts=stereo,"
                        f"alimiter=limit=0.95,atrim=0:{render_dur:.4f}[a_final]"
                    )

            filter_graph_str = ";\n".join(filter_lines)
            filter_script = tmp_dir / "filtergraph.txt"
            filter_script.write_text(filter_graph_str, encoding="utf-8")
            if len(filter_graph_str) < 20000:
                filter_args = ["-filter_complex", filter_graph_str]
            else:
                filter_args = ["-/filter_complex", str(filter_script)]

            # Choose encoder candidates (try NVENC first when enabled & available, then CPU fallback)
            encoder_candidates: list[tuple[str, list[str]]] = []
            if options.video_codec == "hevc":
                if options.use_hw_accel and caps.nvenc_hevc:
                    encoder_candidates.append(
                        ("hevc_nvenc", ["-c:v", "hevc_nvenc", "-preset", "p4", "-cq", str(options.crf + 2)])
                    )
                encoder_candidates.append(
                    ("libx265", ["-c:v", "libx265", "-preset", "medium", "-crf", str(options.crf + 4)])
                )
            elif options.video_codec == "vp9":
                encoder_candidates.append(
                    ("libvpx-vp9", ["-c:v", "libvpx-vp9", "-crf", str(options.crf + 10), "-b:v", "0"])
                )
            else:
                if options.use_hw_accel and caps.nvenc_h264:
                    nv_args = ["-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", str(options.crf + 2)]
                    if options.video_bitrate:
                        nv_args.extend(["-b:v", options.video_bitrate])
                    encoder_candidates.append(("h264_nvenc", nv_args))
                cpu_args = ["-c:v", "libx264", "-preset", options.preset, "-crf", str(options.crf)]
                encoder_candidates.append(("libx264", cpu_args))

            audio_enc = "libopus" if options.audio_codec == "opus" else "aac"
            last_error = ""
            used_encoder = ""
            final_cmd: list[str] = []

            for enc_name, enc_args in encoder_candidates:
                cmd = [
                    ffmpeg,
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-progress",
                    "pipe:1",
                    *input_args,
                    *filter_args,
                    "-map",
                    "[v_final]",
                    "-map",
                    "[a_final]",
                    *enc_args,
                    "-pix_fmt",
                    options.pixel_format,
                    "-r",
                    f"{fps:.3f}",
                    "-c:a",
                    audio_enc,
                    "-b:a",
                    options.audio_bitrate,
                    "-ar",
                    str(sr),
                    "-ac",
                    "2",
                    "-t",
                    f"{render_dur:.4f}",
                ]
                if out_path.suffix.lower() in (".mp4", ".mov", ".m4v"):
                    cmd.extend(["-movflags", "+faststart"])
                cmd.append(str(out_path))

                ok, stderr_text = self._run_with_progress(cmd, render_dur, options.progress_callback)
                if ok and out_path.exists():
                    used_encoder = enc_name
                    final_cmd = cmd
                    break
                last_error = stderr_text
                warnings.append(f"Encoder '{enc_name}' failed ({stderr_text[:180]}); trying fallback.")

            if not used_encoder:
                return RenderResult(
                    ok=False,
                    output_path=str(out_path),
                    duration=render_dur,
                    render_seconds=round(time.perf_counter() - t0, 3),
                    encoder_used="",
                    warnings=warnings,
                    error=f"All encoders failed: {last_error}",
                )

            integrity: dict[str, Any] = {}
            if options.verify_output:
                integrity = verify_export_integrity(
                    out_path,
                    expected_width=w,
                    expected_height=h,
                    expected_duration=render_dur,
                    expect_audio=True,
                )

            return RenderResult(
                ok=integrity.get("ok", True),
                output_path=str(out_path),
                duration=integrity.get("duration", render_dur),
                render_seconds=round(time.perf_counter() - t0, 3),
                encoder_used=used_encoder,
                ffmpeg_command=final_cmd,
                integrity=integrity,
                warnings=warnings + integrity.get("warnings", []),
                error="; ".join(integrity.get("issues", [])),
            )

    def _build_audio_clip_chain(
        self,
        clip: Clip,
        track_volume: float,
        eff_dur: float,
        local_start: float,
        render_dur: float,
        sample_rate: int,
    ) -> str:
        parts: list[str] = [
            f"aformat=sample_rates={sample_rate}:channel_layouts=stereo",
            "asetpts=PTS-STARTPTS",
        ]
        tempo = _build_atempo_chain(clip.speed)
        if tempo:
            parts.append(tempo)
        parts.append(f"atrim=0:{eff_dur:.4f}")
        parts.append("asetpts=PTS-STARTPTS")

        if clip.audio.denoise:
            nf = max(-80, min(-20, int(-22 - clip.audio.denoise_strength * 25)))
            nr = max(6, min(30, int(8 + clip.audio.denoise_strength * 14)))
            parts.append("highpass=f=75,lowpass=f=15000")
            parts.append(f"afftdn=nf={nf}:nr={nr}")

        if clip.audio.normalize:
            parts.append("dynaudnorm=f=150:g=15:p=0.9")

        if clip.audio.fade_in > 0.01:
            fi = min(eff_dur * 0.5, clip.audio.fade_in)
            parts.append(f"afade=t=in:st=0:d={fi:.3f}")
        if clip.audio.fade_out > 0.01:
            fo = min(eff_dur * 0.5, clip.audio.fade_out)
            parts.append(f"afade=t=out:st={max(0.0, eff_dur - fo):.3f}:d={fo:.3f}")

        gain = round(max(0.0, clip.audio.volume * track_volume), 4)
        if abs(gain - 1.0) > 1e-3:
            parts.append(f"volume={gain:.4f}")

        delay_sec = max(0.0, local_start + clip.audio.sync_offset)
        delay_ms = int(round(delay_sec * 1000))
        if delay_ms > 0:
            parts.append(f"adelay={delay_ms}:all=1")
            parts.append("asetpts=PTS-STARTPTS")

        parts.append(f"apad=whole_dur={render_dur:.4f}")
        parts.append(f"atrim=0:{render_dur:.4f}")
        parts.append("asetpts=PTS-STARTPTS")
        return ",".join(parts)

    def _run_with_progress(
        self,
        cmd: list[str],
        total_dur: float,
        progress_cb: Callable[[float, str], None] | None,
    ) -> tuple[bool, str]:
        with tempfile.TemporaryFile(mode="w+b") as err_file:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=err_file,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            assert proc.stdout is not None

            for line in proc.stdout:
                line = line.strip()
                if line.startswith("out_time_us=") and progress_cb:
                    try:
                        us = int(line.split("=", 1)[1])
                        pct = max(0.0, min(99.0, (us / 1_000_000.0) / max(0.1, total_dur) * 100.0))
                        progress_cb(round(pct, 1), f"Rendering ({pct:.0f}%)")
                    except ValueError:
                        pass
                elif line == "progress=end" and progress_cb:
                    progress_cb(100.0, "Finalizing export")

            rc = proc.wait()
            err_file.seek(0)
            stderr_text = err_file.read().decode("utf-8", errors="replace").strip()
            return rc == 0, stderr_text
