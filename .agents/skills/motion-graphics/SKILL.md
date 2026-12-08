---
name: motion-graphics
description: Programmatic Motion Graphics, Dynamic VFX, and Procedural SFX skill for AI Video Studio. Generates 17 animated alpha-channel (RGBA qtrle) motion graphics across 5 categories, 7 synthesized 48kHz WAV sound effects, timed FFmpeg dynamic effects (camera_shake, glitch, impact_flash, bloom_glow), and one-call synchronized impact moments like "PERFECT TIMING".
---

# Programmatic Motion Graphics & SFX Skill — AI Video Studio

Skill nativa de Antigravity para crear y sincronizar Motion Graphics animados con canal alfa real (`RGBA` → `qtrle` `.mov`), efectos visuales dinámicos FFmpeg y diseño sonoro procedural en **AI Video Studio**.

## Catálogo de 17 Motion Graphics programáticos (5 categorías)

1. **Texto animado:** `impact_title`, `kinetic_typography`, `beat_pulse_text`
2. **Gameplay HUD y reacciones:** `kill_notification`, `health_bar_hud`, `score_counter`, `victory_banner`
3. **Efectos dinámicos:** `particle_burst`, `impact_flash`, `animated_mask_reveal`
4. **Gráficos informativos:** `stat_bar_chart`, `comparison_card`, `animated_callout`
5. **Gráficos cinematográficos:** `cinematic_intro`, `cinematic_outro`, `animated_lower_third`, `logo_reveal`

## 7 Efectos de Sonido (SFX) Procedurales (48 kHz Estéreo WAV)

`impact_boom`, `whoosh`, `riser`, `hitmarker`, `glitch_zap`, `pop`, `victory_chime`

## 6 Efectos Visuales Dinámicos FFmpeg (con ventana temporal `start_sec` / `end_sec`)

`camera_shake`, `glitch`, `impact_flash`, `cinematic_bars`, `bloom_glow`, `chromatic_aberration`

## Ejemplo estrella: Momento de impacto sincronizado ("PERFECT TIMING")

En una sola llamada crea el título animado con física de resorte + partículas + `camera_shake` + `impact_flash` en el clip de vídeo + `impact_boom` SFX sincronizado en audio:

### Python SDK
```python
res = studio.add_impact_moment(
    text="PERFECT TIMING",
    subtitle_text="FRAME-EXACT PLAY",
    timeline_start=2.5,
    duration=2.4,
    accent_color="#22d3ee",
    particles=True,
    camera_shake=True,
    impact_flash=True,
    sfx="impact_boom",
)
```

### Crear cualquier Motion Graphic individual
```python
studio.create_motion_graphic(
    graphic_type="kill_notification",
    title="HEADSHOT x3",
    subtitle="STREAK ACTIVE",
    timeline_start=5.0,
    duration=2.2,
    position="top_right",
    accent_color="#ef4444",
    sfx="hitmarker",
)
```

### CLI
```powershell
uv run studio-cli --project <project_id> impact --title "PERFECT TIMING" --subtitle "CLUTCH" --start 2.5 --duration 2.4
uv run studio-cli --project <project_id> motion-graphic --type kill_notification --title "ELIMINATED" --start 4.0 --sfx hitmarker
```

### MCP / REST API
- MCP: `studio_create_motion_graphic`, `studio_add_impact_moment`, `studio_add_sfx`
- REST: `GET /api/motion/catalog`, `POST /api/motion/create`, `POST /api/motion/impact`, `POST /api/motion/sfx`, `GET /api/motion/preview/{clip_id}`

## Ventajas de esta arquitectura

- **Cero Chromium / cero Node en render:** 100% Python (Pillow + NumPy físicas de resorte + pipe raw RGBA a FFmpeg `qtrle`).
- **Canal alfa real** compuesto sobre cualquier clip de vídeo sin bordes negros.
- **Vista previa instantánea:** genera automáticamente un PNG del fotograma clave para la GUI Web y para inspección visual con `read_file`.
