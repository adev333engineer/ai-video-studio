# Investigación Profunda de Skills de Edición Audiovisual y Motion Graphics

**Fecha:** 2026-12-07  
**Objetivo:** Evaluar repositorios de *Claude Agent Skills*, flujos programáticos de edición y motores de Motion Graphics para evolucionar **AI Video Studio** sin reemplazar su núcleo ni añadir dependencias pesadas o licencias restrictivas.

---

## 1. Inventario de Skills y Repositorios Investigados

| Repositorio / Proyecto | Especialidad | Tecnologías | Licencia | Qué aporta a AI Video Studio | Decisión de Adaptación |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`AgriciDaniel/claude-shorts`** | Clips virales desde vídeos largos | Claude Code `SKILL.md`, `faster-whisper`, Remotion, FFmpeg | Open Source (MIT) | Rúbrica de puntuación en 5 dimensiones (*hook, densidad de valor, narrativa, dinamismo, remate*) y recorte *audio-aware* que evita cortar a mitad de palabra. | **Adaptado** como `viral_clips` skill ejecutable en Python + `SKILL.md`. |
| **`BusyBee3333/viral-video-edit-skills`** | Montajes de gameplay y *beat-sync* | Claude/Codex `SKILL.md`, análisis de picos/onsets, FFmpeg | Open Source | Detección de *beats*/onsets musicales, cortes sincronizados al ritmo, VFX reactivos al audio y control de calidad de entrega. | **Adaptado** en `gameplay_editing` y `cinematic_editing` (detección de *beats* con SciPy + sincronización de impactos/SFX). |
| **`nateherkai/herk-edit-kit`** | YouTube largo, *talking-head* y retención | Claude Code `SKILL.md`, HyperFrames, GSAP, Whisper | Open Source | Estructura narrativa para retención (*Cold Open Hook*, ritmo de capítulos, tarjetas de Motion Graphics, revisión EDL y eliminación de errores/pausas). | **Adaptado** como `youtube_longform` skill con generación automática de capítulos y *cold open*. |
| **`myceldigital/remotion-claude-skill`** (`remotion-motion-designer`) | Motion Design profesional | Claude `SKILL.md`, Remotion, física de resortes | Open Source | Los **12 Principios de Animación**, física de resortes amortiguados (*Hooke's Law spring*), anticipación, *overshoot*, desenfoque y profundidad cinematográfica. | **Adaptado** al núcleo `motion/physics.py` y `motion/generators.py` en Python/NumPy/Pillow sin depender de Chromium/Remotion. |
| **`haidrrrry/claude-remotion-skill`** & **`remotion-dev/skills`** | Videos programáticos React | Remotion (React/TS), Node.js, Chromium | **Remotion License** (pago para empresas >3 o apps automator) | Patrón declarativo *Prompt → Código → Composición parametrizada*. | **Patrón adoptado sin dependencia Remotion** para mantener licencia MIT 100% libre y evitar render lento con Chromium. |
| **`francozanardi/pycaps`** | Subtítulos animados estilo redes | Python, Whisper, CSS/HTML | **MIT** | Plantillas de subtítulos cinéticos (pop-in, resaltado por palabra, palabras clave enfatizadas, zonas seguras). | **Adaptado** en `advanced_subtitles` (8 estilos editables en `.ass` avanzado con animación `\t(\fscx\fscy)` y palabras clave). |
| **`Jakeschincariol/master-skills` (`/edit`)** & **`social-media-skills/video-editing-skill`** | Edición multipaso de creadores | `SKILL.md`, Whisper, FFmpeg | **MIT** | Reglas estrictas de mezcla (-14 LUFS), subtítulos de 1–4 palabras en zonas seguras, *punch-ins* para ocultar cortes bruscos. | **Integrado** en el núcleo de `advanced_subtitles`, `viral_clips` y `youtube_longform`. |
| **`LottieFiles/motion-design-skill`** | Animaciones vectoriales UI | `SKILL.md`, Lottie JSON | Open Source | Curvas de suavizado (*easing*), jerarquía visual, entradas/salidas limpias en gráficos informativos y *lower-thirds*. | **Adaptado** a gráficos informativos (`stat_bar_chart`, `comparison_card`, `animated_callout`) y *lower-thirds* animados. |
| **`heygen-com/hyperframes`** & **`calesthio/OpenMontage`** | Composición determinista multi-herramienta | HTML/GSAP/FFmpeg/Blender | Open Source | Arquitectura de orquestación multi-pipeline donde múltiples skills comparten artefactos y un timeline determinista. | **Adaptado** como `SkillRegistry` + `SkillOrchestrator` dentro de AI Video Studio. |

---

## 2. Evaluación de Tecnologías de Motion Graphics

| Tecnología | Integración con AI Video Studio | Velocidad de Render | Dependencias Extras | Licencia | Veredicto |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Motor Procedural Python (`NumPy` + `SciPy` + `Pillow` + `FFmpeg qtrle/vp9 RGBA`)** | **Nativa 100%** (mismo proceso Python, acceso directo a timeline, audio beats, assets y `TimelineRenderer`) | **Muy Alta** (segundos por animación 1080p/60fps con pipe `rawvideo` → `qtrle` sin I/O de miles de PNGs) | **Ninguna nueva** (ya instalado en `.venv`) | **MIT** | **ELEGIDO COMO MOTOR PRINCIPAL** |
| **FFmpeg Dynamic VFX (`rgbashift`, `crop` shake, `eq` flash, `setpts` speed ramp, `drawbox` letterbox)** | **Nativa 100%** (en tiempo de render sobre el vídeo base sin pasos extra) | **Extrema** (acelerado en RTX NVENC) | **Ninguna** | GPLv3 binario aislado | **ELEGIDO PARA VFX DINÁMICOS Y CÁMARA** |
| **Remotion** | Media (subproceso Node + Chromium) | Media-Lenta (Chromium frame a frame) | Chromium + Node bundle pesado | Dual/Comercial (restrictiva en apps automator) | Descartado como dependencia obligatoria; se adoptan sus principios de física/springs. |
| **Motion Canvas** | Media (Node/Canvas + editor web propio) | Media | Vite + Canvas server adicional | MIT | Descartado como motor separado; principios de secuencias integrados en Python. |
| **ManimCE** | Media (Python + Cairo + LaTeX) | Media-Lenta | MiKTeX/LaTeX (~2 GB) + Pango/Cairo nativos Windows | MIT | Opcional futuro solo para fórmulas matemáticas complejas. |
| **Blender VSE/3D** | Baja-Media (binario externo >1 GB) | Variable (Eevee/Cycles) | Instalación externa de Blender | GPL | Descartado para v2.0 local ligera; innecesario para Motion Graphics 2D/2.5D y HUDs. |

---

## 3. Conclusiones Clave

1. **Adaptación real frente a simple consulta:** Las skills de Claude Code funcionan combinando un `SKILL.md` (criterio editorial) con scripts aislados. En **AI Video Studio**, cada skill se convierte en **un módulo ejecutable de Python conectado a la API interna + un `SKILL.md` adaptado para Antigravity**, de modo que Antigravity puede tanto invocar la skill en un comando como personalizar cada parámetro.
2. **Motor de Motion Graphics 100% nativo y editable:** Usar `NumPy` (física de resortes + sistemas de partículas) + `Pillow` (render vectorial/tipográfico RGBA con *glow* gaussiano) canalizado por *pipe* de memoria (`rawvideo`) a `FFmpeg qtrle` (QuickTime Animation RGBA sin pérdida) permite generar títulos de impacto, HUDs de gameplay, gráficos estadísticos, *lower-thirds*, intros y revelados de logo **desde cero en segundos**, e integrarlos directamente como clips en la pista `OV1` del timeline.
3. **Diseño sonoro procedural integrado:** Combinar Motion Graphics con un sintetizador local de SFX (`impact_boom`, `whoosh`, `riser`, `hitmarker`, `glitch_zap`, `pop`, `victory_chime`) sincronizado al milisegundo eleva drásticamente el impacto audiovisual sin depender de descargas externas ni licencias de bancos de sonido.
