# AI Video Studio v2.0 — Autonomous AI-First Video Editing Suite

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![MCP Server](https://img.shields.io/badge/Protocol-MCP%20Server-6E40C9)](https://modelcontextprotocol.io/)
[![FastAPI + React](https://img.shields.io/badge/Stack-FastAPI%20%2B%20React%20%2B%20FFmpeg-009688)](https://fastapi.tiangolo.com/)
[![Tests](https://img.shields.io/badge/E2E%20Tests-12%2F12%20Passing-brightgreen)](tests/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **Local-first, AI-native Non-Linear Video Editor (NLE)** controllable across **5 unified live-synced surfaces** (Python SDK, JSON CLI, MCP Server, FastAPI/WebSocket API, and React Studio Web GUI) — featuring **5 composable editing skills**, **7 Antigravity Agent Skills (`SKILL.md`)**, **17 programmatic RGBA Motion Graphics with Hooke's-law spring physics**, **7 procedural 48 kHz stereo SFX + BPM beat detection**, **9 kinetic ASS subtitle presets**, **14 editable templates**, self-improving telemetry/macros, and **RTX NVENC hardware export** for YouTube, TikTok, and Instagram.

[English Documentation](#-architecture-5-unified-control-surfaces) · [Resumen en Español](#-resumen-en-español)

---

## Architecture: 5 Unified Control Surfaces

All surfaces operate on the exact same `StudioController` and synchronize in real time over WebSocket (`/ws`) with the React NLE workspace:

```mermaid
flowchart LR
    subgraph Surfaces["5 Control Surfaces"]
        S1["Python SDK\nStudioController"]
        S2["JSON CLI\nstudio-cli"]
        S3["MCP Server\nstudio-mcp"]
        S4["REST API + WS\n127.0.0.1:8765"]
        S5["React Studio GUI\nMonitor · Timeline · Skills/MG"]
    end

    S1 & S2 & S3 & S4 & S5 --> Ctrl["StudioController & SkillOrchestrator"]

    subgraph Engines["Autonomous Production Engines (100% Local)"]
        E1["AI Analysis\nfaster-whisper · PySceneDetect · OpenCV · SciPy BPM"]
        E2["5 Composable Skills\nGameplay · Viral 9:16 · YouTube · Cinematic · Subtitles"]
        E3["Programmatic Motion Graphics\n17 RGBA Templates · Spring Physics · Particles (qtrle)"]
        E4["Procedural Audio & SFX\n7 48kHz WAV SFX · -14 LUFS · Auto-Ducking"]
        E5["FFmpeg Pipeline\n6 Windowed VFX · 12 Color Looks · ASS Captions · NVENC"]
    end

    Ctrl --> E1 & E2 & E3 & E4 & E5
    E5 --> Out["Verified Exports\nYouTube 16:9 · TikTok/Reels 9:16 · IG 1:1 + Storyboards"]
```

---

## Core Capabilities (v2.0)

### 1. 5 Executable Editing Skills + Multi-Skill Orchestrator
Combine any set of skills on a shared `SkillContext` via `studio.orchestrate_skills(...)`, backed by **7 Antigravity `SKILL.md` playbooks** inside [`.agents/skills/`](.agents/skills/):

| Skill ID | Focus | Key Capabilities |
|---|---|---|
| `gameplay_editing` | Narrative Gameplay | Classifies `hook`, `action_peak`, `tension`, `clutch_climax`, `victory`/`defeat`; cuts dead air while preserving match continuity; punch zooms, `gaming_hdr`, HUD overlays & SFX. |
| `viral_clips` | TikTok / Reels / Shorts (9:16) | Transparent 5-dimension attention rubric (hook, energy, completeness, visual dynamics, payoff), audio-pause boundary snapping, smart face/motion 9:16 reframing, and mandatory burned-in captions. |
| `youtube_longform` | Long-Form Storytelling | Peak-moment Cold Open, animated intro/outro, silence removal, V2 B-roll cutaways, `-14 LUFS` auto-ducked music, automatic chapter markers & copy-ready YouTube timestamps. |
| `cinematic_editing` | Trailers & Music Montages | SciPy spectral-flux BPM/beat detection, 5 film looks (`cinematic_teal_orange`, `noir_contrast`, `golden_hour`, `cyberpunk_neon`, `vintage_35mm`), `2.39:1` anamorphic bars, bloom, grain & 3-stage speed ramping. |
| `advanced_subtitles` | Kinetic Subtitles (`libass`) | **9 creator styles** (`hormozi_pop`, `gaming_neon`, `mrbeast_impact`, `iman_clean`, `tiktok_bold`, `karaoke_highlight`, etc.) with ASS spring bounce (`\t(\fscx\fscy)`), power-word emphasis, mobile 9:16 safe-wrap & `.srt`/`.vtt`/`.ass` export. |

### 2. 17 Programmatic RGBA Motion Graphics (Zero After Effects / Browser Required)
Rendered natively in Python (`Pillow` + `NumPy` Hooke's-law spring physics + deterministic particle systems) and piped lossless to FFmpeg `qtrle` `.mov` with true alpha channel + live PNG preview:
- **Animated Text:** `impact_title`, `kinetic_typography`, `beat_pulse_text`
- **Gameplay HUD & Reactions:** `kill_notification`, `health_bar_hud`, `score_counter`, `victory_banner`
- **Dynamic FX:** `particle_burst`, `impact_flash`, `animated_mask_reveal`
- **Informational:** `stat_bar_chart`, `comparison_card`, `animated_callout`
- **Cinematic:** `cinematic_intro`, `cinematic_outro`, `animated_lower_third`, `logo_reveal`
- **One-Call Impact Combo (`add_impact_moment`):** synchronizes `impact_title` + particles + windowed `camera_shake` + `impact_flash` + synthesized `impact_boom` SFX in a single call.

### 3. Procedural Audio, Dynamic VFX & Self-Improvement Telemetry
- **7 Synthesized 48 kHz Stereo SFX:** `impact_boom`, `whoosh`, `riser`, `hitmarker`, `glitch_zap`, `pop`, `victory_chime` + **SciPy BPM/beat detector**.
- **6 Windowed FFmpeg VFX (`start`/`end`):** `camera_shake`, `impact_flash`, `glitch` (`rgbashift`), `cinematic_bars`, `bloom_glow`, `chromatic_aberration`, plus **12 color grading presets**.
- **14 Built-in Editable Templates + CRUD** with live parameter overrides (`apply_template`).
- **Telemetry & Reusable Macros (`TelemetryOptimizer`):** tracks NVENC/CPU render speeds, skill runs, recurring errors, and exports reusable workflow macros.

---

## Verified Test Evidence (12/12 E2E Passing)

| Suite | Result | Verified Coverage |
|---|---|---|
| `tests/test_studio_comprehensive.py` | **7/7 PASSED** | Ingestion, timeline engine, silence removal, Whisper transcription, smart 9:16 reframe, REST/CLI/MCP parity, full autonomous package export |
| `tests/test_skills_and_motion_graphics.py` | **5/5 PASSED** | All 17 RGBA Motion Graphics with verified alpha, 7/7 procedural SFX, beat detection, `"PERFECT TIMING"` render diff (`MAD > 6.0`), all 5 skills + `SkillOrchestrator`, template CRUD, telemetry/macros |
| Live GUI + Real Gameplay Validation | **0 Console/Network Errors** | Tested live on `1080p60` & `9:16` vertical gameplay exports with 0.0 s A/V drift and visual storyboard inspection |

---

## Project Structure

```text
ai-video-studio/
├── backend/ai_video_studio/
│   ├── ai/                  # Analyzer, Planner, Smart 9:16 Reframe, faster-whisper Transcriber
│   ├── api/                 # FastAPI REST routes & live WebSocket sync server
│   ├── audio/               # Loudnorm -14 LUFS, afftdn denoise, sidechain auto-ducking
│   ├── automation/          # Python SDK (StudioController), JSON CLI, MCP server (studio-mcp)
│   ├── core/                # Pydantic timeline models, ProjectManager, TimelineEngine
│   ├── export/              # JobManager & platform export profiles (NVENC / CPU fallback)
│   ├── motion/              # 17 RGBA generators, Hooke's-law spring physics, 7 procedural SFX
│   ├── skills/              # 5 executable editing skills + SkillRegistry + SkillOrchestrator
│   ├── telemetry/           # Render metrics, recommendations & workflow macros
│   ├── templates/           # 14 built-in presets + custom template CRUD
│   └── video/               # FFmpeg renderer, probe, graphics, kinetic ASS subtitles
├── frontend/                # React + TypeScript + Tailwind + Vite NLE Web GUI
├── .agents/skills/          # 7 Antigravity Agent Skills (SKILL.md)
├── AI Video Studio/         # Architecture, Capabilities, Motion Graphics, Research & Manuals
├── examples/                # SDK, API & multi-skill orchestration demos
├── tests/                   # Synthetic media generator + 12 E2E automated tests
└── pyproject.toml           # uv / Hatchling package config
```

---

## Quick Start

### Prerequisites
- **Python 3.12** & [`uv`](https://docs.astral.sh/uv/)
- **FFmpeg & FFprobe** on `PATH` (or placed in `tools/ffmpeg/bin/`)
- **Node.js 20+** (only if rebuilding the React frontend)
- *(Optional)* NVIDIA GPU with NVENC — automatically falls back to `libx264` CPU encoding when unavailable.

### 1. Install & Generate Synthetic Test Media

```powershell
git clone https://github.com/adev333engineer/ai-video-studio.git
cd ai-video-studio
uv sync
uv run python tests/generate_test_media.py
```

### 2. Run the Full 12-Test E2E Suite

```powershell
uv run pytest -v tests/test_studio_comprehensive.py tests/test_skills_and_motion_graphics.py
```

### 3. Launch the Web NLE + REST/WebSocket Server

```powershell
# Build frontend once (optional if already built)
npm install --prefix frontend
npm run build --prefix frontend

# Launch studio on http://127.0.0.1:8765
.\launch_studio.ps1 -OpenBrowser
```

### 4. Operate via CLI or MCP Server

```powershell
# CLI examples
uv run studio-cli list-skills
uv run studio-cli list-motion
uv run studio-cli produce-package "test_assets" --name "Autonomous Showcase"

# MCP server (stdio)
uv run studio-mcp
```

Add to your MCP client (`mcp_config.json`):
```json
{
  "mcpServers": {
    "ai-video-studio": {
      "command": "uv",
      "args": ["--directory", "/path/to/ai-video-studio", "run", "studio-mcp"]
    }
  }
}
```

---

## Resumen en Español

**AI Video Studio v2.0** es un estudio de edición de vídeo no lineal (NLE) **100% local y diseñado para agentes de IA**, sincronizado en directo con una interfaz web moderna en React:

- **5 superficies unificadas:** Python SDK (`StudioController`), CLI JSON (`studio-cli`), servidor MCP nativo (`studio-mcp`), API REST/WebSocket y GUI NLE en React.
- **5 skills de edición combinables + 7 playbooks `SKILL.md`:** `gameplay_editing`, `viral_clips` (9:16 con rúbrica honesta de 5 dimensiones y subtítulos quemados obligatorios), `youtube_longform`, `cinematic_editing` (BPM/beats + speed ramping) y `advanced_subtitles` (9 estilos cinéticos en `libass` con rebote elástico y ajuste seguro móvil).
- **17 Motion Graphics programáticos RGBA con canal alfa real (`qtrle`) + 7 SFX procedurales (48 kHz):** físicas de resorte de Hooke, sistema de partículas determinista, combo `"PERFECT TIMING"` en 1 llamada y 6 VFX dinámicos FFmpeg con ventanas temporales.
- **Exportación verificada con RTX NVENC (y fallback CPU)** y **12/12 pruebas E2E automatizadas en verde**, sin enviar vídeos ni credenciales a servidores externos.

---

## License

MIT License — see [LICENSE](LICENSE). External FFmpeg binaries (installed separately by the user) remain under their respective GPL/LGPL licenses; see [DEPENDENCIES_AND_LICENSES.md](AI%20Video%20Studio/DEPENDENCIES_AND_LICENSES.md).
