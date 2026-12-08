# Registro de Cambios (CHANGELOG) — AI Video Studio

## [2.0.0] — 2026-12-07

### Añadido — Ecosistema de Skills, Motion Graphics Programáticos, SFX, Plantillas y Auto-Mejora
- **Investigación y Diseño Evolutivo:** Nuevos documentos `SKILLS_RESEARCH.md`, `SKILLS_INTEGRATION.md`, `MOTION_GRAPHICS.md`, `AI_VIDEO_STUDIO_CAPABILITIES.md`, índice `AI Video Studio/skills/README.md` y script reutilizable `AI Video Studio/scripts/run_evolution_workflow.py`.
- **Motor de Motion Graphics Programáticos (`motion/generators.py`, `motion/physics.py`):** 17 animaciones con canal alfa real (`RGBA` → FFmpeg `qtrle` `.mov`) en 5 categorías (Texto, Gameplay HUD, Efectos Dinámicos, Gráficos Informativos y Gráficos Cinematográficos) con físicas de resorte de Hooke, partículas deterministas y generación automática de vista previa PNG.
- **Combo Sincronizado `add_impact_moment`:** Genera en una sola llamada un momento de impacto completo (ej. `"PERFECT TIMING"` con título animado, partículas, `camera_shake`, `impact_flash` y `impact_boom` SFX).
- **Motor de Diseño Sonoro Procedural y Beats (`motion/sfx.py`):** 7 efectos de sonido sintetizados a 48 kHz estéreo (`impact_boom`, `whoosh`, `riser`, `hitmarker`, `glitch_zap`, `pop`, `victory_chime`) + detector de BPM y beats musicales (`detect_audio_beats`).
- **6 Efectos Visuales Dinámicos FFmpeg + 5 Looks de Color Cinematográficos (`video/renderer.py`):** `camera_shake`, `impact_flash`, `glitch` (`rgbashift`), `cinematic_bars` (2.39:1), `bloom_glow`, `chromatic_aberration`, con soporte de ventanas temporales `start`/`end`; presets `cinematic_teal_orange`, `noir_contrast`, `golden_hour`, `cyberpunk_neon`, `vintage_35mm`.
- **5 Skills Especializadas Ejecutables + `SkillRegistry` + `SkillOrchestrator` (`skills/`):** `gameplay_editing`, `viral_clips`, `youtube_longform`, `cinematic_editing` y `advanced_subtitles`, más 6 playbooks `SKILL.md` adaptados para Antigravity en `.agents/skills/`.
- **Subtítulos Cinéticos Avanzados (`video/subtitles.py`):** 4 nuevos presets de creadores (`hormozi_pop`, `gaming_neon`, `mrbeast_impact`, `iman_clean`), animación ASS spring bounce (`\t(\fscx\fscy)`) y resaltado automático de palabras clave (`POWER_WORDS`).
- **Sistema de Plantillas Editables (`templates/manager.py`):** 14 plantillas integradas (`AI Video Studio/presets/builtin_presets.json`) + CRUD de plantillas personalizadas (`AI Video Studio/templates/custom_templates.json`) con overrides al vuelo.
- **Telemetría y Auto-Mejora (`telemetry/optimizer.py`):** Registro de operaciones, rendimiento de render NVENC/CPU, ejecuciones de skills, detección de secuencias repetidas, sugerencias accionables y macros reutilizables.
- **Integración Total en 5 Superficies:** Nuevos métodos en `StudioController` SDK, 8 subcomandos en `studio-cli`, 9 herramientas en `studio-mcp`, 17 rutas en FastAPI REST y nuevo panel React **Skills/MG** con monitor alfa en vivo y clips fucsia de Motion Graphics en la línea de tiempo.
- **Pruebas y Demostraciones:** Nueva suite `tests/test_skills_and_motion_graphics.py` (5/5 PASSED), ejemplo `examples/skills_and_motion_demo.py` y demostración real Antes/Después en *Left 4 Dead 2* (`exports/evolution_demo/`).

### Corregido durante Pruebas y QA Visual v2.0.0
- Ajuste de claves de catálogo en `SkillsMotionPanel.tsx` (`id` para skills y `name` para motion graphics) verificado en navegador real.
- Corrección de desborde lateral en subtítulos largos en vertical `9:16` detectado en el storyboard visual: cambio a `WrapStyle: 0`, márgenes horizontales seguros del 8.5% y partición inteligente por ancho de caracteres en `video/subtitles.py`.

---

## [1.0.0] — 2026-12-06

### Añadido
- **Investigación y Arquitectura:** Matriz comparativa de 8 ecosistemas/repositorios AI/Claude Code/MCP (`RESEARCH_FINDINGS.md`), arquitectura de 5 superficies (`ARCHITECTURE.md`) y auditoría de dependencias/licencias (`DEPENDENCIES_AND_LICENSES.md`).
- **Motor de Timeline (`core/`):** Esquemas Pydantic v2, multipista (`video`, `overlay`, `audio`, `subtitle`), corte/división/recorte/fusión/reordenamiento/velocidad, historial `undo`/`redo` (100 pasos), autoguardado rotatorio, recuperación ante fallos y exportación OpenTimelineIO (`.otio`).
- **Motor de Vídeo y Gráficos (`video/`):** Compilador determinista FFmpeg 9.1 `-filter_complex` con aceleración NVIDIA RTX NVENC (`h264_nvenc`/`hevc_nvenc`) y respaldo CPU `libx264`; transiciones `xfade` sin deriva A/V; 8 presets de color + sliders; 11 efectos visuales; 9 animaciones + seguimiento `smart_reframe`; títulos/lower-thirds/intros/outros RGBA de alta definición con Pillow; subtítulos `.srt`/`.vtt`/`.ass` con 5 presets (incluyendo karaoke palabra por palabra); generación de *storyboards* visuales y verificación post-exportación con `ffprobe`.
- **Motor de Audio (`audio/`):** Detección de silencios y recorte en cascada sincronizado con subtítulos, medición EBU R128 (`loudnorm`), reducción de ruido (`afftdn` + filtros vocales), normalización dinámica (`dynaudnorm`), música de fondo con *auto-ducking* (`sidechaincompress`) y extracción de formas de onda.
- **Inteligencia Artificial Local (`ai/`):** Transcripción local con `faster-whisper` (marcas de tiempo por palabra, decodificación directa vía FFmpeg), detección de escenas (`PySceneDetect`), detección multimodal de *highlights* (audio + movimiento + escenas + ganchos), clasificación automática de medios, recomendaciones accionables, reencuadre inteligente `16:9 -> 9:16` con OpenCV (más modo `gameplay_split`), y planificador de instrucciones en lenguaje natural.
- **Exportación (`export/`):** 8 perfiles integrados (YouTube 1080p/60fps/4K, TikTok 9:16 / Gameplay Split-Cam, Instagram Reels/Stories/Square), CRUD de perfiles personalizados, exportación de rangos, exportación multiplataforma por lotes y cola asíncrona de trabajos.
- **Automatización (`automation/` y `api/`):** `StudioController` SDK, CLI JSON (`studio-cli`), servidor MCP (`studio-mcp` compatible con `mcp 2.x` y proxy en vivo hacia la GUI), servidor FastAPI REST + WebSocket (`/ws`) y skill nativa de Antigravity (`.agents/skills/ai-video-studio/SKILL.md`).
- **Interfaz Gráfica (`frontend/`):** Aplicación web moderna React 19 + TypeScript + Vite + Tailwind CSS con los 9 paneles funcionales y atajos de teclado.
- **Pruebas y Ejemplos (`tests/`, `examples/`, `test_assets/`):** Generador de medios sintéticos libres de derechos (con voz hablada real, silencio deliberado, 3 escenas de gameplay, música y gráfico), suite de 7 pruebas E2E (`pytest`) y 2 ejemplos ejecutables.

### Corregido durante Pruebas E2E y Validación Visual
- Compatibilidad con `mcp 2.3.0` (`MCPServer` en lugar de `FastMCP`).
- Compatibilidad con FFmpeg 9.1 (`-filter_complex` / `-/filter_complex` en lugar de `-filter_complex_script` eliminado).
- Compatibilidad con PyAV 19 / `faster-whisper` decodificando audio 16 kHz directamente con FFmpeg en `numpy.ndarray`.
- Compatibilidad con OpenCV 5.1 (detector ligero seguro sin `cv2.CascadeClassifier`).
- Prevención de *deadlock* en `stderr` de FFmpeg durante renders largos redirigiendo `stderr` a archivo temporal.
- Eliminación de muestras `NaN` en cadenas `loudnorm` + `sidechaincompress` mediante `dynaudnorm` por clip y `aformat=sample_fmts=fltp`.
- Corrección de reintento CUDA roto en `CTranslate2` dentro del mismo proceso cuando faltan DLLs de cuDNN.
- Orden de generación de subtítulos previo a `remove_silences()` en `produce_full_package` para mantener sincronía exacta de palabras.
- Corrección en `TimelinePanel.tsx` de propagación `onClick` al seleccionar clips y limpieza global `window` de `dragState` para evitar solapamientos visuales.
