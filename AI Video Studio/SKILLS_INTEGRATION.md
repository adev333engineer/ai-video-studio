# Integración y Adaptación de Skills en AI Video Studio

## 1. De Claude Agent Skills a Capacidades Nativas de Antigravity

Las skills diseñadas para Claude Code suelen depender de `~/.claude/skills/`, herramientas de shell ad-hoc o subprocesos de Remotion/DaVinci. Para adaptarlas íntegramente a **Antigravity** dentro de **AI Video Studio**, cada skill se implementa con **doble capa sincronizada**:

1. **Capa Ejecutable (`backend/ai_video_studio/skills/`):**
   - Hereda de `BaseEditingSkill`, con metadatos, esquema de parámetros, validaciones y acceso al `SkillContext` (que expone `StudioController`, `MotionGraphicsEngine`, `SFXEngine`, `TemplateManager` y `TelemetryTracker`).
   - Se registra en `SkillRegistry` y puede invocarse desde Python SDK, CLI (`studio-cli`), REST API, MCP (`studio-mcp`) y la interfaz gráfica web.
2. **Capa de Conocimiento Operativo (`.agents/skills/<skill-name>/SKILL.md`):**
   - Conserva y adapta los criterios editoriales (narrativa, ritmo, zonas seguras, física de animación, sincronización) apuntando directamente a las funciones reales de **AI Video Studio**.

---

## 2. Arquitectura del Ecosistema de Skills y Orquestador

```mermaid
flowchart LR
    USER["Instrucción / Objetivo"] --> ORCH["SkillOrchestrator"]
    ORCH --> REG["SkillRegistry"]
    REG --> S1["gameplay_editing"]
    REG --> S2["viral_clips"]
    REG --> S3["youtube_longform"]
    REG --> S4["cinematic_editing"]
    REG --> S5["advanced_subtitles"]

    S1 & S2 & S3 & S4 & S5 --> CTX["SkillContext Compartido"]
    CTX --> CTRL["StudioController (Timeline / FFmpeg / IA)"]
    CTX --> MG["MotionGraphicsEngine (RGBA + VFX)"]
    CTX --> SFX["ProceduralSFXEngine (48kHz WAV)"]
    CTX --> TPL["TemplateManager (Editables)"]
    CTX --> TEL["TelemetryOptimizer (Auto-mejora)"]
```

### Cómo se Combinan Varias Skills en un Mismo Trabajo
El **`SkillOrchestrator`** analiza el tipo de vídeo y las instrucciones recibidas (o recibe una lista explícita de skills) y ejecuta un flujo unificado compartiendo proyecto, recursos, marcadores, subtítulos y pistas:

- **Ejemplo Gameplay → TikTok/Reels:** `gameplay_editing` (detecta jugadas y crea narrativa + HUD/impacto + SFX) → `viral_clips` (encuadre 9:16 + múltiples versiones) → `advanced_subtitles` (estilo `hormozi_pop` o `gaming_neon` con resaltado de palabras clave).
- **Ejemplo Vídeo Largo YouTube:** `youtube_longform` (*Cold Open* + capítulos + B-roll + música con *auto-ducking* + CTA) → `cinematic_editing` (etalonaje + transiciones suaves) → `advanced_subtitles` (`youtube_clean`).
- **Ejemplo Montaje Cinematográfico:** `cinematic_editing` (detección de *beats* musicales + *speed ramp* + *letterbox* 2.39:1 + etalonaje `cinematic_teal_orange`) → `motion_graphics` (títulos cinéticos sincronizados al ritmo).

---

## 3. Mapa de Adaptación de Skills Especializadas

| Skill | Inspiración Claude / OSS | Dependencias Sustituidas | Capacidades Reales Integradas |
| :--- | :--- | :--- | :--- |
| **`gameplay_editing`** | `BusyBee3333`, `auto-editor` | Scripts Bash/Remotion → `StudioController` + `MotionGraphicsEngine` + `SFXEngine` | Arco narrativo (hook/setup/climax/victoria), detección de jugadas y reacciones, eliminación de tiempos muertos, zooms dinámicos, `camera_shake` + `impact_flash`, HUD/killfeed/victoria, SFX sincronizados. |
| **`viral_clips`** | `AgriciDaniel/claude-shorts`, `Melvynx` | Remotion captions → `advanced_subtitles` + `TimelineRenderer` | Rúbrica de 5 dimensiones, recorte respetando pausas de voz, clips autocontenidos (inicio/desarrollo/final), múltiples versiones 9:16 (`blur_bg`, `smart_reframe`, `gameplay_split`), subtítulos obligatorios. |
| **`youtube_longform`** | `nateherkai/herk-edit-kit`, `master-skills` | HyperFrames/EDL → `TimelineEngine` + `graphics.py` | *Cold Open* automático (adelanto de 4 s del clímax), intro/outro animadas, eliminación de redundancias, inserción de B-roll, música ambiental con *ducking*, generación automática de **capítulos de YouTube** (`00:00 ...`). |
| **`cinematic_editing`** | `myceldigital`, `BusyBee3333` | After Effects/Resolve → FFmpeg `setpts` speed ramp + `colorbalance`/`eq` + SciPy beat detector | Detección de *beats*/BPM de música, cortes al ritmo, *speed ramping* (rápido → cámara lenta → rápido), barras anamórficas 2.39:1, looks de color cinematográficos, *vignette*, *grain* y *bloom*. |
| **`advanced_subtitles`** | `pycaps`, `claude-shorts` | Playwright/Chromium CSS → Generador `.ass` avanzado con etiquetas `\t`, `\fscx`, `\fscy`, `\bord` | 8 estilos profesionales editables (`hormozi_pop`, `gaming_neon`, `iman_clean`, `mrbeast_impact`, `tiktok_bold`, `karaoke_highlight`, `youtube_clean`, `cinematic_minimal`), énfasis automático de palabras clave, ajuste de líneas y zonas seguras inteligentes. |
