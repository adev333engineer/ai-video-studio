"""FastAPI REST API, media streaming, background job tracking, and live WebSocket Studio sync."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import shutil
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI, File, HTTPException, Query, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from ..automation.sdk import StudioController
from ..config import EXPORTS_DIR, FRONTEND_DIST_DIR, PROJECTS_DIR
from ..core.models import Project
from ..export.job_manager import ExportJob


class ConnectionHub:
    """Broadcasts live project and job state updates to all connected Studio GUI tabs."""

    def __init__(self) -> None:
        self._clients: set[WebSocket] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    async def connect(self, ws: WebSocket) -> None:
        self._loop = asyncio.get_running_loop()
        await ws.accept()
        self._clients.add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self._clients.discard(ws)

    async def broadcast(self, message: dict[str, Any]) -> None:
        dead: list[WebSocket] = []
        for ws in list(self._clients):
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._clients.discard(ws)

    def broadcast_threadsafe(self, message: dict[str, Any]) -> None:
        if self._loop and self._loop.is_running() and self._clients:
            asyncio.run_coroutine_threadsafe(self.broadcast(message), self._loop)


class NewProjectReq(BaseModel):
    name: str = "AI Video Studio Project"
    width: int = 1920
    height: int = 1080
    fps: float = 30.0
    target_platform: str = "youtube"


class LoadProjectReq(BaseModel):
    project_id: str


class ImportMediaReq(BaseModel):
    path: str
    add_to_timeline: bool = False
    track_id: str | None = None


class ImportFolderReq(BaseModel):
    folder_path: str
    recursive: bool = False
    auto_analyze: bool = True


class AddTrackReq(BaseModel):
    name: str
    track_type: str = "video"
    volume: float = 1.0


class AddClipReq(BaseModel):
    asset_id: str | None = None
    track_id: str | None = None
    timeline_start: float | None = None
    source_start: float = 0.0
    source_end: float | None = None
    speed: float = 1.0
    name: str | None = None


class SplitClipReq(BaseModel):
    split_at_timeline: float


class CutClipReq(BaseModel):
    cut_start: float
    cut_end: float
    ripple: bool = True


class TrimClipReq(BaseModel):
    source_start: float | None = None
    source_end: float | None = None
    ripple: bool = False


class MergeClipsReq(BaseModel):
    clip_ids: list[str]
    gap: float = 0.0
    transition_type: str = "none"
    transition_duration: float = 0.5


class AddEffectReq(BaseModel):
    effect_type: str
    intensity: float = 0.5
    params: dict[str, Any] = {}


class TextOverlayReq(BaseModel):
    text: str
    timeline_start: float = 0.0
    duration: float = 4.0
    subtitle_text: str = ""
    style: str = "title"
    font_size: int = 64
    color: str = "#FFFFFF"
    accent_color: str = "#6366F1"
    bg_color: str = "#0F172A"
    bg_opacity: float = 0.82
    position: str = "center"
    x: float = 0.5
    y: float = 0.5
    track_id: str = "ov1"


class IntroOutroReq(BaseModel):
    kind: str
    title: str
    subtitle: str = ""
    duration: float = 2.5
    accent_color: str = "#6366F1"
    bg_color: str = "#0B1020"


class BackgroundMusicReq(BaseModel):
    asset_id: str
    timeline_start: float = 0.0
    duration: float | None = None
    volume: float = 0.25
    fade_in: float = 1.0
    fade_out: float = 1.5
    duck_under_speech: bool = True


class RemoveSilencesReq(BaseModel):
    clip_id: str | None = None
    noise_db: float = -35.0
    min_duration: float = 0.6
    keep_padding: float = 0.12
    ripple: bool = True


class GenerateSubtitlesReq(BaseModel):
    asset_id: str | None = None
    language: str | None = None
    model_size: str = "tiny"
    preset: str = "tiktok_bold"


class HighlightsReq(BaseModel):
    asset_id: str | None = None
    clip_duration: float = 10.0
    max_highlights: int = 4


class VerticalClipReq(BaseModel):
    asset_id: str | None = None
    start: float = 0.0
    end: float | None = None
    profile_id: str = "tiktok_vertical"
    reframe_mode: str | None = None
    burn_subtitles: bool = True
    output_path: str | None = None


class InstructReq(BaseModel):
    instruction: str
    dry_run: bool = False


class ProducePackageReq(BaseModel):
    folder_path: str
    project_name: str = "Autonomous Creator Package"
    youtube_profile: str = "youtube_1080p"
    vertical_profiles: list[str] | None = None
    generate_captions: bool = True
    remove_dead_air: bool = True


class ExportReq(BaseModel):
    profile_id: str | None = "youtube_1080p"
    profile_ids: list[str] | None = None
    output_path: str | None = None
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    video_codec: str | None = None
    audio_codec: str | None = None
    video_bitrate: str | None = None
    audio_bitrate: str | None = None
    crf: int | None = None
    reframe_mode: str | None = None
    burn_subtitles: bool | None = None
    start_time: float | None = None
    end_time: float | None = None
    use_hw_accel: bool = True


class StoryboardReq(BaseModel):
    target: str
    num_frames: int = 9


def create_app(controller: StudioController | None = None) -> FastAPI:
    ctrl = controller or StudioController()
    hub = ConnectionHub()

    @asynccontextmanager
    async def _lifespan(_app: FastAPI):
        hub.bind_loop(asyncio.get_running_loop())
        yield

    api = FastAPI(
        title="AI Video Studio API",
        version="1.0.0",
        description="Autonomous AI-First Non-Linear Video Editor REST + WebSocket API",
        lifespan=_lifespan,
    )
    api.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def _on_project_change(proj: Project, action: str) -> None:
        hub.broadcast_threadsafe(
            {"event": "project_updated", "action": action, "project": ctrl.get_full_project()}
        )

    def _on_job_change(job: ExportJob) -> None:
        hub.broadcast_threadsafe({"event": "job_updated", "job": job.to_dict()})

    ctrl.engine.add_listener(_on_project_change)
    ctrl.job_manager.add_listener(_on_job_change)

    api.state.controller = ctrl
    api.state.hub = hub

    # ------------------------------------------------------------------
    # WebSocket Live Sync
    # ------------------------------------------------------------------
    @api.websocket("/ws")
    async def ws_endpoint(ws: WebSocket) -> None:
        await hub.connect(ws)
        try:
            await ws.send_json({"event": "connected", "project": ctrl.get_full_project(), "jobs": ctrl.job_manager.list_jobs()})
            while True:
                msg = await ws.receive_text()
                if msg == "ping":
                    await ws.send_json({"event": "pong"})
        except WebSocketDisconnect:
            hub.disconnect(ws)
        except Exception:
            hub.disconnect(ws)

    # ------------------------------------------------------------------
    # System & Projects
    # ------------------------------------------------------------------
    @api.get("/api/health")
    def health() -> dict[str, Any]:
        return {"ok": True, "service": "ai-video-studio", "project_id": ctrl.project.id}

    @api.get("/api/hardware")
    def hardware() -> dict[str, Any]:
        return ctrl.get_hardware_info()

    @api.get("/api/project")
    def get_project() -> dict[str, Any]:
        return ctrl.get_full_project()

    @api.get("/api/projects")
    def list_projects() -> dict[str, Any]:
        return {"ok": True, "projects": ctrl.list_projects()}

    @api.post("/api/projects/new")
    def new_project(req: NewProjectReq) -> dict[str, Any]:
        return ctrl.new_project(req.name, req.width, req.height, req.fps, req.target_platform)

    @api.post("/api/projects/save")
    def save_project() -> dict[str, Any]:
        return ctrl.save_project()

    @api.post("/api/projects/load")
    def load_project(req: LoadProjectReq) -> dict[str, Any]:
        try:
            return ctrl.load_project(req.project_id)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.post("/api/projects/{project_id}/recover")
    def recover_project(project_id: str) -> dict[str, Any]:
        try:
            return ctrl.recover_project(project_id)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.post("/api/projects/export-otio")
    def export_otio() -> dict[str, Any]:
        return ctrl.export_otio()

    @api.patch("/api/project/settings")
    def update_settings(payload: dict[str, Any]) -> dict[str, Any]:
        return ctrl.update_project_settings(source="api", **payload)

    # ------------------------------------------------------------------
    # Media & Streaming
    # ------------------------------------------------------------------
    @api.post("/api/media/import")
    def import_media(req: ImportMediaReq) -> dict[str, Any]:
        try:
            return ctrl.import_media(req.path, add_to_timeline=req.add_to_timeline, track_id=req.track_id, source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/media/upload")
    async def upload_media(
        file: UploadFile = File(...),
        add_to_timeline: bool = Query(default=False),
    ) -> dict[str, Any]:
        uploads_dir = ctrl.project_manager.project_dir(ctrl.project.id) / "uploads"
        uploads_dir.mkdir(parents=True, exist_ok=True)
        safe_name = Path(file.filename or "upload.bin").name
        dest = uploads_dir / safe_name
        with dest.open("wb") as f:
            shutil.copyfileobj(file.file, f)
        try:
            return ctrl.import_media(dest, add_to_timeline=add_to_timeline, source="gui")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/media/import-folder")
    def import_folder(req: ImportFolderReq) -> dict[str, Any]:
        try:
            return ctrl.import_folder(req.folder_path, recursive=req.recursive, auto_analyze=req.auto_analyze, source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.delete("/api/media/{asset_id}")
    def delete_media(asset_id: str, remove_clips: bool = True) -> dict[str, Any]:
        try:
            return ctrl.remove_asset(asset_id, remove_clips=remove_clips, source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get("/api/media/{asset_id}/stream")
    def stream_media(asset_id: str) -> FileResponse:
        asset = ctrl.project.assets.get(asset_id)
        if not asset or not Path(asset.path).exists():
            raise HTTPException(status_code=404, detail="Media asset not found")
        return FileResponse(asset.path)

    @api.get("/api/media/{asset_id}/thumbnail")
    def get_thumbnail(asset_id: str) -> FileResponse:
        asset = ctrl.project.assets.get(asset_id)
        if not asset or not asset.thumbnail_path or not Path(asset.thumbnail_path).exists():
            raise HTTPException(status_code=404, detail="Thumbnail not found")
        return FileResponse(asset.thumbnail_path, media_type="image/jpeg")

    @api.post("/api/media/storyboard")
    def storyboard(req: StoryboardReq) -> dict[str, Any]:
        try:
            return ctrl.extract_storyboard(req.target, num_frames=req.num_frames)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # ------------------------------------------------------------------
    # Timeline, Tracks & Clips
    # ------------------------------------------------------------------
    @api.get("/api/timeline/inspect")
    def inspect_timeline() -> dict[str, Any]:
        return ctrl.inspect_timeline()

    @api.get("/api/timeline/validate")
    def validate_timeline() -> dict[str, Any]:
        return ctrl.validate_timeline()

    @api.post("/api/timeline/undo")
    def undo() -> dict[str, Any]:
        return ctrl.undo(source="api")

    @api.post("/api/timeline/redo")
    def redo() -> dict[str, Any]:
        return ctrl.redo(source="api")

    @api.get("/api/logs")
    def logs(limit: int = 80) -> dict[str, Any]:
        return {"ok": True, "logs": ctrl.get_operation_log(limit=limit)}

    @api.post("/api/tracks")
    def add_track(req: AddTrackReq) -> dict[str, Any]:
        return ctrl.add_track(req.name, req.track_type, req.volume, source="api")

    @api.patch("/api/tracks/{track_id}")
    def update_track(track_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return ctrl.update_track(track_id, source="api", **payload)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.delete("/api/tracks/{track_id}")
    def remove_track(track_id: str) -> dict[str, Any]:
        try:
            return ctrl.remove_track(track_id, source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/clips")
    def add_clip(req: AddClipReq) -> dict[str, Any]:
        try:
            return ctrl.add_clip(**req.model_dump(), source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.patch("/api/clips/{clip_id}")
    def update_clip(clip_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return ctrl.update_clip(clip_id, source="api", **payload)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.delete("/api/clips/{clip_id}")
    def delete_clip(clip_id: str, ripple: bool = False) -> dict[str, Any]:
        try:
            return ctrl.delete_clip(clip_id, ripple=ripple, source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/clips/{clip_id}/split")
    def split_clip(clip_id: str, req: SplitClipReq) -> dict[str, Any]:
        try:
            return ctrl.split_clip(clip_id, req.split_at_timeline, source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/clips/{clip_id}/cut")
    def cut_clip(clip_id: str, req: CutClipReq) -> dict[str, Any]:
        try:
            return ctrl.cut_clip(clip_id, req.cut_start, req.cut_end, req.ripple, source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/clips/{clip_id}/trim")
    def trim_clip(clip_id: str, req: TrimClipReq) -> dict[str, Any]:
        try:
            return ctrl.trim_clip(clip_id, req.source_start, req.source_end, req.ripple, source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/clips/{clip_id}/duplicate")
    def duplicate_clip(clip_id: str) -> dict[str, Any]:
        try:
            return ctrl.duplicate_clip(clip_id, source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/clips/merge")
    def merge_clips(req: MergeClipsReq) -> dict[str, Any]:
        try:
            return ctrl.merge_clips(**req.model_dump(), source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/clips/{clip_id}/effects")
    def add_effect(clip_id: str, req: AddEffectReq) -> dict[str, Any]:
        try:
            return ctrl.apply_effect(clip_id, req.effect_type, req.intensity, req.params, source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/clips/{clip_id}/auto-reframe")
    def auto_reframe(clip_id: str) -> dict[str, Any]:
        try:
            return ctrl.auto_reframe_clip(clip_id, source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/overlays/text")
    def add_text_overlay(req: TextOverlayReq) -> dict[str, Any]:
        return ctrl.add_text_overlay(**req.model_dump(), source="api")

    @api.post("/api/overlays/intro-outro")
    def add_intro_outro(req: IntroOutroReq) -> dict[str, Any]:
        return ctrl.add_intro_outro(**req.model_dump(), source="api")

    @api.post("/api/audio/background-music")
    def add_bgm(req: BackgroundMusicReq) -> dict[str, Any]:
        try:
            return ctrl.add_background_music(**req.model_dump(), source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # ------------------------------------------------------------------
    # Subtitles
    # ------------------------------------------------------------------
    @api.put("/api/subtitles")
    def set_subtitles(payload: dict[str, Any]) -> dict[str, Any]:
        return ctrl.add_subtitles(
            cues=payload.get("cues", []),
            preset=payload.get("preset"),
            replace=payload.get("replace", True),
            source="api",
        )

    @api.patch("/api/subtitles/style")
    def update_sub_style(payload: dict[str, Any]) -> dict[str, Any]:
        preset = payload.pop("preset", None)
        return ctrl.update_subtitle_style(preset=preset, source="api", **payload)

    @api.patch("/api/subtitles/{cue_id}")
    def update_sub_cue(cue_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            cue = ctrl.engine.update_subtitle_cue(cue_id, source="api", **payload)
            return {"ok": True, "cue": cue.model_dump()}
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.delete("/api/subtitles/{cue_id}")
    def delete_sub_cue(cue_id: str) -> dict[str, Any]:
        try:
            ctrl.engine.delete_subtitle_cue(cue_id, source="api")
            return {"ok": True, "deleted_id": cue_id}
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.post("/api/subtitles/export")
    def export_subs(format: str = "srt") -> dict[str, Any]:
        return ctrl.export_subtitles(format=format)

    # ------------------------------------------------------------------
    # AI Automation Endpoints
    # ------------------------------------------------------------------
    @api.post("/api/ai/remove-silences")
    def ai_remove_silences(req: RemoveSilencesReq) -> dict[str, Any]:
        return ctrl.remove_silences(**req.model_dump(), source="api")

    @api.post("/api/ai/subtitles")
    def ai_subtitles(req: GenerateSubtitlesReq) -> dict[str, Any]:
        try:
            return ctrl.generate_subtitles(
                asset_id=req.asset_id,
                language=req.language,
                model_size=req.model_size,
                preset=req.preset,  # type: ignore[arg-type]
                source="api",
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/ai/analyze/{asset_id}")
    def ai_analyze_one(asset_id: str) -> dict[str, Any]:
        try:
            return ctrl.analyze_asset(asset_id)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/ai/analyze-all")
    def ai_analyze_all() -> dict[str, Any]:
        return ctrl.analyze_all_assets()

    @api.post("/api/ai/highlights")
    def ai_highlights(req: HighlightsReq) -> dict[str, Any]:
        try:
            return ctrl.generate_highlights(**req.model_dump())
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get("/api/ai/recommendations")
    def ai_recommendations() -> dict[str, Any]:
        return ctrl.recommend_edits()

    @api.post("/api/ai/vertical-clip")
    def ai_vertical_clip(req: VerticalClipReq) -> dict[str, Any]:
        try:
            return ctrl.create_vertical_clip(**req.model_dump())
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/ai/instruct")
    def ai_instruct(req: InstructReq) -> dict[str, Any]:
        return ctrl.execute_instruction(req.instruction, dry_run=req.dry_run)

    @api.post("/api/ai/produce-package")
    def ai_produce_package(req: ProducePackageReq) -> dict[str, Any]:
        return ctrl.produce_full_package(**req.model_dump())

    # ------------------------------------------------------------------
    # Skills Ecosystem, Motion Graphics, SFX, Templates & Telemetry
    # ------------------------------------------------------------------
    @api.get("/api/skills")
    def list_skills() -> dict[str, Any]:
        return {"ok": True, "skills": ctrl.list_skills()}

    @api.post("/api/skills/{skill_id}/run")
    def run_skill(skill_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            return ctrl.run_skill(skill_id, **(payload or {}))
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/skills/orchestrate")
    def orchestrate_skills(payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return ctrl.orchestrate_skills(
                goal=payload.get("goal", ""),
                skill_ids=payload.get("skill_ids"),
                params_by_skill=payload.get("params_by_skill"),
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get("/api/motion/catalog")
    def motion_catalog() -> dict[str, Any]:
        return {"ok": True, "motion_graphics": ctrl.list_motion_graphics(), "sfx": ctrl.list_sfx()}

    @api.post("/api/motion/create")
    def create_motion_graphic(payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return ctrl.create_motion_graphic(**payload, source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/motion/impact")
    def add_impact_moment(payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return ctrl.add_impact_moment(**payload, source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/motion/sfx")
    def add_sfx(payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return ctrl.add_sfx(**payload, source="api")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get("/api/motion/preview/{clip_id}")
    def motion_preview(clip_id: str) -> FileResponse:
        try:
            _, clip = ctrl.engine.find_clip(clip_id)
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        prev = clip.motion_graphic.preview_frame_path if clip.motion_graphic else None
        if not prev or not Path(prev).exists():
            raise HTTPException(status_code=404, detail="Motion graphic preview not found")
        return FileResponse(prev, media_type="image/png")

    @api.post("/api/ai/beats")
    def ai_beats(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            p = payload or {}
            return ctrl.detect_beats(asset_id=p.get("asset_id"), sensitivity=float(p.get("sensitivity", 0.65)))
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get("/api/templates")
    def list_templates(category: str | None = None) -> dict[str, Any]:
        return {"ok": True, "templates": ctrl.list_templates(category=category)}

    @api.post("/api/templates")
    def save_template(payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return ctrl.save_template(
                template_id=payload["id"],
                name=payload["name"],
                category=payload["category"],
                editable_params=payload.get("editable_params", {}),
                description=payload.get("description", ""),
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.patch("/api/templates/{template_id}")
    def update_template(template_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return ctrl.update_template(template_id, payload.get("overrides", payload))
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.delete("/api/templates/{template_id}")
    def delete_template(template_id: str) -> dict[str, Any]:
        return ctrl.delete_template(template_id)

    @api.post("/api/templates/{template_id}/apply")
    def apply_template(template_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            p = payload or {}
            return ctrl.apply_template(
                template_id=template_id,
                overrides=p.get("overrides"),
                target_clip_id=p.get("target_clip_id"),
                timeline_start=float(p.get("timeline_start", 0.0)),
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get("/api/telemetry/report")
    def telemetry_report() -> dict[str, Any]:
        return ctrl.get_improvement_report()

    @api.post("/api/telemetry/macros")
    def save_macro(payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return ctrl.save_workflow_macro(
                macro_id=payload["id"],
                name=payload["name"],
                steps=payload.get("steps", []),
                description=payload.get("description", ""),
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/telemetry/macros/{macro_id}/run")
    def run_macro(macro_id: str) -> dict[str, Any]:
        try:
            return ctrl.run_workflow_macro(macro_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    # ------------------------------------------------------------------
    # Export Profiles & Render Queue
    # ------------------------------------------------------------------
    @api.get("/api/profiles")
    def list_profiles() -> dict[str, Any]:
        return {"ok": True, "profiles": ctrl.list_export_profiles()}

    @api.post("/api/profiles")
    def save_profile(payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return ctrl.create_custom_profile(payload)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.delete("/api/profiles/{profile_id}")
    def del_profile(profile_id: str) -> dict[str, Any]:
        return ctrl.delete_custom_profile(profile_id)

    @api.post("/api/export/sync")
    def export_sync(req: ExportReq) -> dict[str, Any]:
        if req.profile_ids and len(req.profile_ids) > 1:
            return ctrl.export_multi_platform(req.profile_ids)
        kwargs = req.model_dump(exclude={"profile_ids"})
        return ctrl.export_video(**kwargs)

    @api.post("/api/export/async")
    def export_async(req: ExportReq) -> dict[str, Any]:
        kwargs = req.model_dump(exclude={"profile_ids"})
        job = ctrl.submit_export_job(profile_ids=req.profile_ids, export_kwargs=kwargs)
        return {"ok": True, "job": job.to_dict()}

    @api.get("/api/jobs")
    def list_jobs() -> dict[str, Any]:
        return {"ok": True, "jobs": ctrl.job_manager.list_jobs()}

    @api.get("/api/jobs/{job_id}")
    def get_job(job_id: str) -> dict[str, Any]:
        job = ctrl.job_manager.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        return {"ok": True, "job": job.to_dict()}

    @api.get("/api/exports")
    def list_exports() -> dict[str, Any]:
        files = []
        for f in sorted(EXPORTS_DIR.glob("*"), key=lambda p: p.stat().st_mtime, reverse=True):
            if f.is_file():
                files.append({"name": f.name, "path": str(f), "size_bytes": f.stat().st_size})
        return {"ok": True, "exports": files[:50]}

    @api.get("/api/exports/file/{filename}")
    def serve_export(filename: str) -> FileResponse:
        target = (EXPORTS_DIR / Path(filename).name).resolve()
        if not target.exists() or target.parent != EXPORTS_DIR.resolve():
            raise HTTPException(status_code=404, detail="Export file not found")
        return FileResponse(target)

    # Serve compiled React frontend if built
    if FRONTEND_DIST_DIR.exists():
        assets_dir = FRONTEND_DIST_DIR / "assets"
        if assets_dir.exists():
            api.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @api.get("/{full_path:path}")
        def serve_spa(full_path: str) -> FileResponse:
            candidate = FRONTEND_DIST_DIR / full_path
            if full_path and candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(FRONTEND_DIST_DIR / "index.html")

    return api


app = create_app()


def run_server(host: str = "127.0.0.1", port: int = 8765) -> None:
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    run_server()
