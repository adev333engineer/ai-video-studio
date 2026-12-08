"""Project persistence, atomic save, rolling autosave, recovery, and OTIO interchange."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..config import PROJECTS_DIR
from .models import Project


class ProjectManager:
    """Manages editable studio projects on disk with autosave and crash recovery."""

    def __init__(self, base_dir: Path | None = None, max_autosaves: int = 12) -> None:
        self.base_dir = base_dir or PROJECTS_DIR
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.max_autosaves = max_autosaves

    def project_dir(self, project_id: str) -> Path:
        p = self.base_dir / project_id
        p.mkdir(parents=True, exist_ok=True)
        return p

    def project_file(self, project_id: str) -> Path:
        return self.project_dir(project_id) / "project.json"

    def autosave_dir(self, project_id: str) -> Path:
        d = self.project_dir(project_id) / "autosave"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _atomic_write(self, target: Path, text: str) -> None:
        tmp = target.with_suffix(target.suffix + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, target)

    def save(self, project: Project, path: Path | None = None) -> Path:
        project.updated_at = datetime.now(timezone.utc).isoformat()
        target = Path(path) if path else self.project_file(project.id)
        target.parent.mkdir(parents=True, exist_ok=True)
        self._atomic_write(target, project.model_dump_json(indent=2))
        return target

    def autosave(self, project: Project) -> Path:
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
        target = self.autosave_dir(project.id) / f"autosave_{ts}.json"
        self._atomic_write(target, project.model_dump_json(indent=2))
        self._prune_autosaves(project.id)
        return target

    def _prune_autosaves(self, project_id: str) -> None:
        files = sorted(self.autosave_dir(project_id).glob("autosave_*.json"))
        while len(files) > self.max_autosaves:
            old = files.pop(0)
            try:
                old.unlink()
            except OSError:
                pass

    def load(self, project_id_or_path: str | Path) -> Project:
        candidate = Path(project_id_or_path)
        if candidate.is_file():
            return Project.model_validate_json(candidate.read_text(encoding="utf-8"))
        pfile = self.project_file(str(project_id_or_path))
        if not pfile.exists():
            raise FileNotFoundError(f"Project '{project_id_or_path}' not found at {pfile}.")
        return Project.model_validate_json(pfile.read_text(encoding="utf-8"))

    def recover_latest(self, project_id: str) -> tuple[Project, Path]:
        """Recover the newest valid autosave snapshot for a project."""
        autosaves = sorted(self.autosave_dir(project_id).glob("autosave_*.json"), reverse=True)
        for snap in autosaves:
            try:
                proj = Project.model_validate_json(snap.read_text(encoding="utf-8"))
                self.save(proj)
                return proj, snap
            except Exception:
                continue
        pfile = self.project_file(project_id)
        if pfile.exists():
            return Project.model_validate_json(pfile.read_text(encoding="utf-8")), pfile
        raise FileNotFoundError(f"No valid project or autosave snapshots found for '{project_id}'.")

    def list_projects(self) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for entry in sorted(self.base_dir.iterdir()):
            if not entry.is_dir() or entry.name.startswith("_"):
                continue
            pfile = entry / "project.json"
            if not pfile.exists():
                continue
            try:
                data = json.loads(pfile.read_text(encoding="utf-8"))
                autosave_count = len(list((entry / "autosave").glob("autosave_*.json"))) if (entry / "autosave").exists() else 0
                results.append(
                    {
                        "id": data.get("id", entry.name),
                        "name": data.get("name", entry.name),
                        "updated_at": data.get("updated_at"),
                        "created_at": data.get("created_at"),
                        "target_platform": data.get("settings", {}).get("target_platform", "youtube"),
                        "asset_count": len(data.get("assets", {})),
                        "autosave_count": autosave_count,
                        "path": str(pfile),
                    }
                )
            except Exception:
                continue
        results.sort(key=lambda r: r.get("updated_at") or "", reverse=True)
        return results

    def export_otio(self, project: Project, output_path: Path | None = None) -> Path:
        """Export timeline in OpenTimelineIO (OTIO 1.0 JSON) format for NLE interoperability."""
        fps = project.settings.fps or 30.0
        otio_tracks = []
        for tr in project.tracks:
            kind = "Audio" if tr.track_type == "audio" else "Video"
            children = []
            cursor = 0.0
            for clip in sorted(tr.clips, key=lambda c: c.timeline_start):
                if clip.timeline_start > cursor + 0.01:
                    gap_dur = clip.timeline_start - cursor
                    children.append(
                        {
                            "OTIO_SCHEMA": "Gap.1",
                            "source_range": {
                                "OTIO_SCHEMA": "TimeRange.1",
                                "start_time": {"OTIO_SCHEMA": "RationalTime.1", "value": 0.0, "rate": fps},
                                "duration": {"OTIO_SCHEMA": "RationalTime.1", "value": round(gap_dur * fps, 3), "rate": fps},
                            },
                        }
                    )
                asset = project.assets.get(clip.asset_id) if clip.asset_id else None
                children.append(
                    {
                        "OTIO_SCHEMA": "Clip.2",
                        "name": clip.name,
                        "media_reference": {
                            "OTIO_SCHEMA": "ExternalReference.1",
                            "target_url": Path(asset.path).as_uri() if asset else "",
                        },
                        "source_range": {
                            "OTIO_SCHEMA": "TimeRange.1",
                            "start_time": {"OTIO_SCHEMA": "RationalTime.1", "value": round(clip.source_start * fps, 3), "rate": fps},
                            "duration": {"OTIO_SCHEMA": "RationalTime.1", "value": round((clip.source_end - clip.source_start) * fps, 3), "rate": fps},
                        },
                        "metadata": {"ai_video_studio": {"clip_id": clip.id, "speed": clip.speed}},
                    }
                )
                cursor = clip.timeline_end
            otio_tracks.append(
                {
                    "OTIO_SCHEMA": "Track.1",
                    "name": tr.name,
                    "kind": kind,
                    "children": children,
                }
            )

        otio_doc = {
            "OTIO_SCHEMA": "Timeline.1",
            "name": project.name,
            "tracks": {
                "OTIO_SCHEMA": "Stack.1",
                "name": "tracks",
                "children": otio_tracks,
            },
            "metadata": {"generator": "AI Video Studio", "project_id": project.id},
        }
        target = Path(output_path) if output_path else (self.project_dir(project.id) / f"{project.id}.otio")
        self._atomic_write(target, json.dumps(otio_doc, indent=2))
        return target
