---
name: gameplay-editing
description: Specialized narrative gameplay editing skill for AI Video Studio. Analyzes recordings, detects climax/action/funny/tension/victory/defeat moments, cuts dead air while preserving match continuity, applies punch zooms, color grading, dynamic VFX, gaming HUD motion graphics, and synchronized procedural SFX.
---

# Gameplay Editing Skill — AI Video Studio

Skill nativa de Antigravity para editar gameplays con estructura narrativa (**Hook → Build-up → Climax → Resolution**), evitando recortes aleatorios y conservando la continuidad real de la partida.

> **Adaptación arquitectónica:** Integra los principios de narrativa y ritmo de workflows de edición automatizada para agentes (como *herk-edit-kit* y *viral-video-edit-skills*), reimplementados en Python puro sobre el motor `TimelineEngine`, `MotionGraphicsEngine` y `ProceduralSFXEngine` de AI Video Studio.

## Capacidades ejecutables

- Analiza audio RMS, picos de acción, densidad de movimiento (OpenCV) y cambios de escena (`PySceneDetect`).
- Clasifica momentos clave: `hook`, `action_peak`, `tension`, `funny_reaction`, `clutch_climax`, `victory`, `defeat`.
- Recorta tiempos muertos respetando la continuidad cronológica de la partida.
- Aplica gradación `gaming_hdr`, `punch_in` zoom en momentos pico, efectos `camera_shake`, `impact_flash`, `glitch` y transiciones rápidas.
- Genera automáticamente Motion Graphics de gameplay (`impact_title`, `kill_notification`, `health_bar_hud`, `score_counter`, `victory_banner`) + efectos de sonido sincronizados (`impact_boom`, `hitmarker`, `whoosh`, `victory_chime`).

## Cómo invocarla desde Antigravity

### Python SDK
```python
from ai_video_studio.automation.sdk import StudioController

studio = StudioController()
res = studio.run_skill(
    "gameplay_editing",
    asset_id=None,                 # usa el vídeo principal del proyecto
    max_moments=3,
    moment_duration=8.0,
    color_preset="gaming_hdr",
    remove_dead_air=True,
    add_impact_title=True,
    impact_text="PERFECT TIMING",
    add_kill_notification=True,
    add_victory_banner=True,
    add_sfx=True,
    transition_type="slideleft",
)
```

### CLI
```powershell
uv run studio-cli --project <project_id> run-skill gameplay_editing --params '{"impact_text":"PERFECT TIMING","add_kill_notification":true,"add_victory_banner":true}'
```

### MCP / REST API
- MCP: `studio_run_skill(skill_id="gameplay_editing", params={...})`
- REST: `POST /api/skills/gameplay_editing/run`

## Combinación recomendada con otras skills

```python
studio.orchestrate_skills(
    goal="Edita este gameplay en formato hype con subtítulos gaming neon y clip vertical para TikTok",
    skill_ids=["gameplay_editing", "advanced_subtitles", "viral_clips"],
    params_by_skill={
        "gameplay_editing": {"impact_text": "CLUTCH TIME", "color_preset": "gaming_hdr"},
        "advanced_subtitles": {"preset": "gaming_neon", "language": "es"},
        "viral_clips": {"versions": ["tiktok_vertical"], "max_clips": 2, "export_files": True},
    },
)
```

## Reglas de calidad obligatorias

1. **Nunca cortar a mitad de una frase o evento sonoro**: respetar el snap de audio (±0.25s).
2. **Inspeccionar visualmente** el storyboard del vídeo exportado (`studio.extract_storyboard(...)` + `read_file`) para validar que los HUDs no tapan la acción principal.
3. **Nunca modificar el vídeo original** del usuario; trabajar siempre sobre referencias en el proyecto.
