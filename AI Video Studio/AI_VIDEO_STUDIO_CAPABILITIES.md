# AI Video Studio v2.0 — Catálogo Completo de Capacidades

Este documento resume todas las capacidades de edición audiovisual, inteligencia artificial, skills especializadas, Motion Graphics programáticos, diseño sonoro procedural, plantillas editables y telemetría disponibles en **AI Video Studio**, junto con cómo Antigravity y el usuario humano pueden utilizarlas.

---

## 1. Superficies de Control Unificadas

Todas las funciones (edición base + evolución v2.0) operan sobre el mismo `StudioController` y se sincronizan en vivo con la interfaz web vía WebSocket (`/ws`):

| Superficie | Punto de entrada | Uso principal |
|---|---|---|
| **Python SDK** | `from ai_video_studio.automation.sdk import StudioController` | Workflows complejos, orquestación multi-skill y scripts autónomos de Antigravity |
| **CLI JSON** | `uv run studio-cli <subcomando>` | Operaciones rápidas de terminal y pipelines automatizados |
| **Servidor MCP** | `uv run studio-mcp` | Herramientas `studio_*` directas para agentes compatibles con MCP |
| **REST API + WebSocket** | `http://127.0.0.1:8765/api/...` y `/ws` | Control remoto e integración en tiempo real con el editor visual |
| **Studio Web GUI (React)** | `Iniciar_AI_Video_Studio.bat` → `http://127.0.0.1:8765` | Revisión visual, panel **Skills/MG**, monitor con alfa en vivo y línea de tiempo multipista |

---

## 2. Ecosistema de 5 Skills Especializadas + Orquestador Multi-Skill

| Skill ID | Nombre | Capacidades Clave | Playbook |
|---|---|---|---|
| `gameplay_editing` | Gameplay Editing Pro | Clasificación de momentos (hook/acción/tensión/clímax/victoria), ensamblaje narrativo cronológico, eliminación de tiempos muertos, `gaming_hdr`, `punch_in`, `camera_shake`, `impact_flash`, HUDs/killfeed y SFX sincronizados | [SKILL.md](../.agents/skills/gameplay-editing/SKILL.md) |
| `viral_clips` | Short-Form & Viral Clips Studio | Rúbrica transparente de 5 dimensiones (hook, energía, completitud, dinámica, payoff), snap a pausas de audio, reencuadre 9:16 inteligente, **subtítulos quemados obligatorios** en TikTok/Reels y exportación multi-versión | [SKILL.md](../.agents/skills/viral-clips/SKILL.md) |
| `youtube_longform` | YouTube Long-Form Storytelling | Cold Open con el mejor momento pico, intro/outro animadas, eliminación de silencios, B-roll en V2, música con auto-ducking `-14 LUFS`, marcadores de capítulo y timestamps listos para YouTube | [SKILL.md](../.agents/skills/youtube-longform/SKILL.md) |
| `cinematic_editing` | Cinematic Editing & Speed Ramping | Detección de BPM/beats musicales (SciPy), looks de cine (`cinematic_teal_orange`, `noir_contrast`, `golden_hour`, `cyberpunk_neon`, `vintage_35mm`), barras 2.39:1, speed ramping de 3 fases con audio sincronizado, bloom, grano y viñeta | [SKILL.md](../.agents/skills/cinematic-editing/SKILL.md) |
| `advanced_subtitles` | Advanced Kinetic Subtitles | 9 estilos de creadores (`hormozi_pop`, `gaming_neon`, `mrbeast_impact`, `iman_clean`, `tiktok_bold`, `karaoke_highlight`, `instagram_modern`, `youtube_clean`, `cinematic_minimal`), animación ASS spring bounce `\t(\fscx\fscy)`, énfasis automático de palabras clave, zonas seguras y exportación `.srt`/`.vtt`/`.ass` | [SKILL.md](../.agents/skills/advanced-subtitles/SKILL.md) |

**Orquestación combinada:** `studio.orchestrate_skills(goal=..., skill_ids=[...], params_by_skill={...})` encadena cualquier combinación de skills sobre un `SkillContext` compartido.

---

## 3. Motor de Motion Graphics Programáticos (17 Plantillas RGBA con Canal Alfa Real)

Generados 100% en Python (Pillow + NumPy físicas de resorte de Hooke + sistema de partículas) transmitidos por pipe RGBA a FFmpeg `qtrle` `.mov` con vista previa PNG automática y composición con transparencia real:

1. **Texto Animado:** `impact_title`, `kinetic_typography`, `beat_pulse_text`
2. **Gameplay HUD y Reacciones:** `kill_notification`, `health_bar_hud`, `score_counter`, `victory_banner`
3. **Efectos Dinámicos:** `particle_burst`, `impact_flash`, `animated_mask_reveal`
4. **Gráficos Informativos:** `stat_bar_chart`, `comparison_card`, `animated_callout`
5. **Gráficos Cinematográficos:** `cinematic_intro`, `cinematic_outro`, `animated_lower_third`, `logo_reveal`

### Combo Sincronizado en Una Llamada (`add_impact_moment`)
`studio.add_impact_moment(text="PERFECT TIMING", ...)` coordina automáticamente:
- Motion Graphic `impact_title` con rebote físico + onda expansiva + partículas
- `camera_shake` en la ventana temporal exacta del clip de vídeo
- `impact_flash` (y opcionalmente `glitch`)
- `impact_boom` (o cualquier otro SFX) sintetizado y alineado en la pista de audio

---

## 4. Efectos Visuales Dinámicos FFmpeg & Looks de Color

- **6 VFX Dinámicos nuevos (con ventana `start`/`end`):** `camera_shake`, `impact_flash`, `glitch` (`rgbashift`), `cinematic_bars` (2.39:1), `bloom_glow`, `chromatic_aberration`.
- **VFX clásicos:** `vignette`, `sharpen`, `blur`, `grain`, `edge_glow`, `grayscale`, `sepia`, `fade_in`, `fade_out`.
- **12 Presets de Color:** `cinematic`, `cinematic_teal_orange`, `noir_contrast`, `golden_hour`, `cyberpunk_neon`, `vintage_35mm`, `vibrant`, `gaming_hdr`, `warm`, `cool`, `bw`, `vintage`.

---

## 5. Diseño Sonoro Procedural (7 SFX a 48 kHz Estéreo) & Análisis Musical

- **SFX integrados sin librerías externas:** `impact_boom`, `whoosh`, `riser`, `hitmarker`, `glitch_zap`, `pop`, `victory_chime`.
- **Detección de BPM y Beats:** `studio.detect_beats()` (flujo espectral SciPy) para alinear cortes y gráficos al ritmo musical.
- **Mezcla profesional:** `afftdn` denoise, normalización `-14 LUFS`, `sidechaincompress` auto-ducking bajo la voz, y retraso de audio multiclip exacto (`adelay=ms:all=1,asetpts=PTS-STARTPTS`).

---

## 6. Sistema de Plantillas Editables & Auto-Mejora Continua

- **14+ plantillas integradas** (`AI Video Studio/presets/builtin_presets.json`) + plantillas personalizadas persistentes (`AI Video Studio/templates/custom_templates.json`) en categorías: `subtitle_style`, `motion_graphic`, `color_grade`, `transition`, `effect`, `gameplay_composition`, `intro_outro`, `informational`.
- **Overrides en vivo:** `studio.apply_template("mg_perfect_timing", overrides={"title": "CLUTCH GOD", "accent_color": "#22D3EE"})`.
- **Telemetría y Auto-Mejora (`TelemetryOptimizer`):** registra acciones, velocidad de render NVENC/CPU, ejecuciones de skills y errores recurrentes en `AI Video Studio/telemetry/studio_metrics.json`; detecta secuencias repetidas y permite guardar/ejecutar **macros reutilizables** (`workflow_macros.json`).
