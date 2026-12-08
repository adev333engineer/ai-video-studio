"""Natural-language instruction interpreter turning Spanish/English prompts into deterministic edit plans."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..automation.sdk import StudioController


class NaturalLanguagePlanner:
    """Parses high-level Spanish/English editing instructions into structured actions & executes them."""

    def plan(self, instruction: str, controller: StudioController) -> list[dict[str, Any]]:
        text = instruction.strip()
        low = text.lower()
        steps: list[dict[str, Any]] = []

        # 1. Folder import if path quoted or mentioned
        path_match = re.search(r'["\']([A-Za-z]:\\[^"\']+|[./][^"\']+)["\']', text)
        if path_match and any(k in low for k in ("import", "carpeta", "folder", "carga", "abre")):
            steps.append({"action": "import_folder", "params": {"folder_path": path_match.group(1)}})

        # 2. Analyze media
        if any(k in low for k in ("analiz", "analyz", "inspeccion", "organiza", "organiz", "highlights", "mejores momentos", "escenas")):
            steps.append({"action": "analyze_all_assets", "params": {}})

        # 3. Ensure imported videos are placed on timeline if timeline is empty
        if not any(tr.clips for tr in controller.project.tracks if tr.track_type == "video"):
            if controller.project.assets or any(s["action"] == "import_folder" for s in steps):
                steps.append({"action": "assemble_videos_on_timeline", "params": {}})

        # 4. Silence removal
        if any(k in low for k in ("silencio", "silence", "pausa", "dead air", "innecesari")):
            steps.append({"action": "remove_silences", "params": {"noise_db": -35.0, "min_duration": 0.6}})

        # 5. Speed adjustments
        speed_m = re.search(r"velocidad\s*(?:a\s*)?([0-9]+(?:[.,][0-9]+)?)x?|speed\s*(?:to\s*)?([0-9]+(?:[.,][0-9]+)?)x?", low)
        if speed_m:
            raw_sp = (speed_m.group(1) or speed_m.group(2)).replace(",", ".")
            try:
                sp = max(0.25, min(4.0, float(raw_sp)))
                steps.append({"action": "set_all_clips_speed", "params": {"speed": sp}})
            except ValueError:
                pass

        # 6. Audio enhancement (denoise + normalize)
        if any(k in low for k in ("audio", "sonido", "ruido", "denoise", "normaliz", "mejora el audio", "mejorar audio")):
            steps.append({"action": "enhance_audio", "params": {"denoise": True, "normalize": True, "target_lufs": -14.0}})

        # 7. Background music if audio asset exists
        if any(k in low for k in ("música", "musica", "music", "fondo")):
            steps.append({"action": "add_available_music", "params": {"volume": 0.25, "duck_under_speech": True}})

        # 8. Color grade / visual effects
        if any(k in low for k in ("cinemat", "color", "vibrant", "hdr", "gameplay", "filtro", "efecto", "effect")):
            preset = "gaming_hdr" if "gameplay" in low else ("cinematic" if "cinemat" in low else "vibrant")
            steps.append({"action": "apply_color_preset", "params": {"preset": preset}})

        # 9. Transitions
        if any(k in low for k in ("transici", "transition", "fade", "dissolve", "wipe")):
            tr_type = "dissolve"
            for candidate in ("wipeleft", "wiperight", "slideleft", "zoomin", "circleopen", "fade"):
                if candidate in low:
                    tr_type = candidate
                    break
            steps.append({"action": "apply_transitions_all", "params": {"transition_type": tr_type, "duration": 0.45}})

        # 10. Intro / Outro
        if any(k in low for k in ("intro", "introducción", "introduccion", "título", "titulo")):
            steps.append(
                {
                    "action": "add_intro",
                    "params": {
                        "title": controller.project.name,
                        "subtitle": "Editado con AI Video Studio",
                        "duration": 2.5,
                    },
                }
            )
        if any(k in low for k in ("outro", "cierre", "despedida", "final")):
            steps.append(
                {
                    "action": "add_outro",
                    "params": {
                        "title": "¡Gracias por ver!",
                        "subtitle": "Suscríbete y activa la campanita",
                        "duration": 2.5,
                    },
                }
            )

        # 11. Subtitles
        if any(k in low for k in ("subtítul", "subtitul", "caption", "transcrib")):
            sub_preset = "tiktok_bold" if ("tiktok" in low or "reel" in low or "vertical" in low) else "youtube_clean"
            steps.append({"action": "generate_subtitles", "params": {"preset": sub_preset}})

        # 12. Platform exports
        if "youtube" in low and any(k in low for k in ("export", "prepara", "genera", "crea", "render", "vídeo", "video")):
            profile = "youtube_4k" if "4k" in low else "youtube_1080p"
            steps.append({"action": "export_profile", "params": {"profile_id": profile}})

        if any(k in low for k in ("tiktok", "vertical", "short", "reel", "instagram")):
            platforms: list[str] = []
            if "tiktok" in low or "short" in low or ("vertical" in low and "instagram" not in low):
                platforms.append("tiktok_gameplay_split" if "split" in low else "tiktok_vertical")
            if "instagram" in low or "reel" in low:
                platforms.append("instagram_reels")
            if "storie" in low or "story" in low:
                platforms.append("instagram_stories")
            if "cuadrad" in low or "square" in low or "1:1" in low:
                platforms.append("instagram_square")
            if not platforms:
                platforms = ["tiktok_vertical"]
            steps.append({"action": "create_vertical_highlights", "params": {"profile_ids": platforms, "max_clips": 2}})

        if not steps:
            steps.append({"action": "recommend_edits", "params": {}})
        return steps

    def execute(self, instruction: str, controller: StudioController, dry_run: bool = False) -> dict[str, Any]:
        plan_steps = self.plan(instruction, controller)
        if dry_run:
            return {"ok": True, "dry_run": True, "instruction": instruction, "plan": plan_steps}

        executed: list[dict[str, Any]] = []
        for step in plan_steps:
            action = step["action"]
            params = step.get("params", {})
            try:
                res = self._run_step(action, params, controller)
                executed.append({"action": action, "params": params, "status": "ok", "result": res})
            except Exception as exc:
                executed.append({"action": action, "params": params, "status": "error", "error": str(exc)})

        return {
            "ok": all(e["status"] == "ok" for e in executed),
            "instruction": instruction,
            "steps_executed": len(executed),
            "results": executed,
        }

    def _run_step(self, action: str, params: dict[str, Any], ctrl: StudioController) -> Any:
        if action == "import_folder":
            return ctrl.import_folder(params["folder_path"])
        if action == "analyze_all_assets":
            return ctrl.analyze_all_assets()
        if action == "assemble_videos_on_timeline":
            added = []
            for asset in ctrl.project.assets.values():
                if asset.media_type == "video":
                    c = ctrl.add_clip(asset_id=asset.id, track_id="v1")
                    added.append(c["id"])
            return {"added_clips": added}
        if action == "remove_silences":
            return ctrl.remove_silences(
                noise_db=params.get("noise_db", -35.0),
                min_duration=params.get("min_duration", 0.6),
            )
        if action == "set_all_clips_speed":
            updated = []
            for tr in ctrl.project.tracks:
                if tr.track_type == "video":
                    for c in tr.clips:
                        if c.clip_type == "video":
                            ctrl.set_clip_speed(c.id, params["speed"])
                            updated.append(c.id)
            return {"updated_clips": updated}
        if action == "enhance_audio":
            updated = []
            for tr in ctrl.project.tracks:
                for c in tr.clips:
                    if c.clip_type in ("video", "audio"):
                        ctrl.adjust_audio(
                            c.id,
                            denoise=params.get("denoise", True),
                            normalize=params.get("normalize", True),
                            target_lufs=params.get("target_lufs", -14.0),
                        )
                        updated.append(c.id)
            return {"enhanced_clips": updated}
        if action == "add_available_music":
            audio_assets = [a for a in ctrl.project.assets.values() if a.media_type == "audio"]
            if not audio_assets:
                return {"skipped": "No audio music asset imported."}
            return ctrl.add_background_music(
                asset_id=audio_assets[0].id,
                volume=params.get("volume", 0.25),
                duck_under_speech=params.get("duck_under_speech", True),
            )
        if action == "apply_color_preset":
            updated = []
            for tr in ctrl.project.tracks:
                if tr.track_type == "video":
                    for c in tr.clips:
                        if c.clip_type == "video":
                            ctrl.apply_color_grade(c.id, preset=params.get("preset", "vibrant"))
                            updated.append(c.id)
            return {"graded_clips": updated}
        if action == "apply_transitions_all":
            v1 = ctrl.engine.ensure_track("video", "v1")
            applied = []
            for c in v1.clips[1:]:
                ctrl.add_transition(
                    c.id,
                    transition_type=params.get("transition_type", "dissolve"),
                    duration=params.get("duration", 0.45),
                )
                applied.append(c.id)
            return {"transitions_added": applied}
        if action == "add_intro":
            return ctrl.add_intro_outro(
                kind="intro",
                title=params.get("title", ctrl.project.name),
                subtitle=params.get("subtitle", ""),
                duration=params.get("duration", 2.5),
            )
        if action == "add_outro":
            return ctrl.add_intro_outro(
                kind="outro",
                title=params.get("title", "Thanks for watching!"),
                subtitle=params.get("subtitle", ""),
                duration=params.get("duration", 2.5),
            )
        if action == "generate_subtitles":
            return ctrl.generate_subtitles(preset=params.get("preset", "youtube_clean"))
        if action == "export_profile":
            return ctrl.export_video(profile_id=params.get("profile_id", "youtube_1080p"))
        if action == "create_vertical_highlights":
            return ctrl.generate_vertical_clips_from_highlights(
                profile_ids=params.get("profile_ids", ["tiktok_vertical"]),
                max_clips=params.get("max_clips", 2),
            )
        if action == "recommend_edits":
            return ctrl.recommend_edits()
        raise ValueError(f"Unknown planner action: {action}")
