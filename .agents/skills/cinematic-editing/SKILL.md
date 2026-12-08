---
name: cinematic-editing
description: Cinematic storytelling and music-synchronized editing skill for AI Video Studio. Detects audio BPM and beat timestamps, applies film color grading (teal & orange, noir, golden hour, vintage 35mm), 2.39:1 anamorphic bars, bloom, grain, vignette, 3-stage speed ramping, and elegant title/chapter motion graphics.
---

# Cinematic Editing Skill — AI Video Studio

Skill nativa de Antigravity para montaje cinematográfico, trailers, montajes musicales y storytelling visual avanzado.

## Capacidades ejecutables

- **Detección de BPM y Beats (`detect_audio_beats`):** analiza flujo espectral con SciPy para alinear cortes, transiciones y gráficos al pulso musical.
- **Looks cinematográficos FFmpeg:** `cinematic_teal_orange`, `noir_contrast`, `golden_hour`, `cyberpunk_neon`, `vintage_35mm`.
- **Óptica y atmósfera:** bandas anamórficas `cinematic_bars` (2.39:1), `bloom_glow`, `vignette`, `grain` y `chromatic_aberration`.
- **Speed Ramping de 3 fases:** acelera/desacelera con `setpts` y audio sincronizado (`atempo`) alrededor del clímax.
- **Títulos cinematográficos:** `cinematic_intro`, `cinematic_outro` y `mask_reveal` con físicas de easing suave.

## Cómo invocarla desde Antigravity

### Python SDK
```python
res = studio.run_skill(
    "cinematic_editing",
    color_preset="cinematic_teal_orange",  # cinematic_teal_orange | noir_contrast | golden_hour | cyberpunk_neon | vintage_35mm
    letterbox=True,
    add_vignette=True,
    add_bloom=True,
    add_grain=True,
    apply_speed_ramp=True,
    slowmo_speed=0.55,
    fast_speed=1.35,
    beat_sync_title="THE FINAL STAND",
)
```

### CLI
```powershell
uv run studio-cli --project <project_id> run-skill cinematic_editing --params '{"color_preset":"cinematic_teal_orange","letterbox":true,"apply_speed_ramp":true}'
```

### MCP / REST API
- MCP: `studio_run_skill(skill_id="cinematic_editing", params={...})`
- REST: `POST /api/skills/cinematic_editing/run`
