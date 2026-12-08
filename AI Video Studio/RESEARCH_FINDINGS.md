# Investigación Previa: Editores Audiovisuales Controlados por IA y Agentes

**Fecha:** 2026-12-06  
**Entorno evaluado:** Windows 11 (x64), AMD Ryzen 5 240 (6 núcleos), NVIDIA GeForce RTX 5050 Laptop GPU (8 GB VRAM, arquitectura Blackwell `sm_120`), 15.3 GB RAM, Python 3.12 (`uv`), Node.js v26.

---

## 1. Panorama Actual del Ecosistema (GitHub & Herramientas Técnicas)

La edición audiovisual automatizada por agentes de programación (Claude Code, Antigravity, Cursor, Codex) ha convergido en **cuatro arquitecturas principales**:

1. **Servidores MCP + Compiladores Deterministas de FFmpeg** (`MakeMyClip/editor`, `KyaniteLabs/kinocut`, `Mnehmos/mnehmos.ffmpeg-llm.mcp`): En lugar de dejar que el LLM escriba comandos `ffmpeg` crudos y propensos a errores de sintaxis o desincronización A/V, el agente manipula un **estado de línea de tiempo en JSON** validado que un compilador determinista traduce a grafos `-filter_complex`.
2. **Editores Locales Híbridos con MCP integrado** (`RychagovSergey/intelligent-video-editor`, `OpenCut-app/OpenCut`, `SPOOKEYfr/Eeyditor`): Combinan una interfaz multipista moderna (React/TypeScript) con un motor local (Python/Rust/FFmpeg) y un servidor MCP para que los cambios del agente se reflejen en tiempo real en la GUI.
3. **Frameworks de Motion Graphics por Código** (`remotion-dev/remotion`, `motion-canvas/motion-canvas`, `digitalsamba/claude-code-video-toolkit`, `CaldiaWorks/antigravity-video-creator`): Excelentes para animaciones vectoriales, tipografía cinética e intros/outros programáticas, pero ineficientes como NLE general para editar horas de gameplay, eliminar silencios, mezclar audio multipista o recortar material grabado.
4. **Puentes MCP hacia NLEs Propietarios** (`lordhoell/davinci-resolve-mcp`, `hetpatel-11/Adobe_Premiere_Pro_MCP`): Potentes si el usuario ya dispone de licencias y suites instaladas localmente, pero totalmente dependientes de software cerrado, pesado y ausente en el sistema actual.

---

## 2. Cómo Funcionan los Proyectos de Claude Code y Su Adaptación a Antigravity

Gran parte de los proyectos más interesantes (`MakeMyClip/editor`, `social-media-skills/video-editing-skill`, `KyaniteLabs/kinocut`, `digitalsamba/claude-code-video-toolkit`) nacieron orientados a **Claude Code**. Sin embargo, su arquitectura es **100% adaptable a Antigravity** porque descansan en tres estándares abiertos que Antigravity soporta de forma nativa o superior:

| Mecanismo en Claude Code | Equivalente / Mejora en Antigravity |
| :--- | :--- |
| **`SKILL.md` / `CLAUDE.md`** | **Antigravity Skills** (`.agents/skills/*/SKILL.md`) con instrucciones y flujos estructurados. |
| **MCP Server (stdio / SSE)** | **MCP Servers nativos** en Antigravity + herramientas tipadas con validación Pydantic. |
| **CLI / Scripts Python-Bash** | **SDK Python + CLI JSON + API REST/WebSocket** ejecutables directamente desde terminal o código. |
| **Inspección visual limitada** | **Ventaja directa de Antigravity**: inspección multimodal nativa de hojas de contacto/frames (`read_file`) + control de escritorio (`windows-mcp`) para probar la GUI real. |

---

## 3. Matriz Comparativa de Alternativas (8 Criterios Obligatorios)

| Proyecto / Stack | 1. Compatibilidad Antigravity | 2. Capacidad de Automatización | 3. Control Real de Timeline | 4. Extensibilidad | 5. Rendimiento | 6. Dependencias y Requisitos | 7. Licencia y Modificación | 8. Limitaciones Técnicas |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`MakeMyClip/editor`** | Alta (MCP + CLI + Skill adaptables) | Alta para *talking-head* (silencios, tomas repetidas, subtítulos) | Media (documento de cortes basado en transcripción) | Media (Node/TS) | Bueno (`ffmpeg` + `whisper.cpp`) | Node.js, FFmpeg, `whisper.cpp` | **MIT** (libre modificación) | Enfocado casi exclusivamente a vídeos hablados; carece de multipista avanzado, etalonaje, reencuadre inteligente 9:16, mezcla/ducking y efectos visuales. |
| **`KyaniteLabs/kinocut`** | Muy Alta (MCP Python + CLI) | Muy Alta (pipelines JSON validados *fail-closed*) | Media (flujo secuencial de pasos, no NLE multipista libre) | Alta (Python modular) | Bueno (FFmpeg) | Python 3.11+, FFmpeg | **Apache 2.0** (libre modificación) | Sin interfaz gráfica interactiva ni vista previa multipista para colaboración humana. |
| **`RychagovSergey/intelligent-video-editor`** | Muy Alta (FastAPI + React + `mcp_server.py`) | Alta (tools de timeline reflejados en UI) | Alta (multipista con clips, cortes y transiciones) | Muy Alta (Python + React) | Bueno (FFmpeg) | Python, Node, FFmpeg, Qwen2.5-VL (pesado) | Open Source (fase temprana) | Dependencia pesada en VLM local; faltan perfiles YouTube/TikTok/IG, subtítulos animados ASS, denoise/loudnorm/ducking, reencuadre vertical inteligente y verificación de exportación. |
| **`Mnehmos/mnehmos.ffmpeg-llm.mcp`** | Alta (MCP 40+ herramientas) | Muy Alta (estado JSON → `-filter_complex`) | Alta (clips, pistas, filtros, capítulos) | Media (TypeScript) | Bueno (FFmpeg) | Node >=18, FFmpeg, OpenRouter (cloud) | Open Source | Sin GUI; depende de APIs cloud (OpenRouter) para análisis visual; ecosistema Node dificulta visión/audio local (OpenCV/Whisper/SciPy). |
| **`OpenCut-app/OpenCut`** | Media (MCP en desarrollo dentro de reescritura) | Media-Alta (cuando madure el nuevo núcleo) | Muy Alta (NLE completo tipo CapCut) | Baja-Media (núcleo Rust en reescritura) | Muy Alto (Rust/WGPU) | Rust 1.97+, Proto, Moon, Bun, `nasm`, opcional Docker/Postgres | **MIT** | Reescritura activa e inestable; toolchain Rust/Bun/nasm ausente en el sistema; render en navegador limitado por RAM/WebCodecs en vídeos largos/4K. |
| **`Remotion` + `claude-code-video-toolkit`** | Muy Alta (React + Skills + `antigravity-video-creator`) | Muy Alta para motion graphics | Media (secuencias en código, no NLE tradicional) | Alta (ecosistema React) | Lento para vídeos largos (render Chromium frame a frame) | Node.js, Chromium, FFmpeg, APIs externas opcionales | **Remotion License** (restrictiva para empresas >3) | Inadecuado para edición rápida de gameplays largos, eliminación de silencios, mezcla multipista o edición visual directa por el humano. |
| **`DaVinci Resolve MCP` / `Premiere MCP`** | Alta vía MCP | Alta (440+ funciones en Resolve) | Máxima (NLE profesional) | Baja (cerrado) | Máximo (GPU nativo) | DaVinci Resolve Studio (pago) o Adobe Premiere (suscripción) | Propietario (puente MIT) | Ninguno está instalado en el equipo; requiere software comercial cerrado; no portable. |
| **Stack Python (`FFmpeg` + `faster-whisper` + `OpenCV` + `PySceneDetect` + `Pillow` + `FastAPI` + `React` + `MCP`) — SOLUCIÓN PROPIA SINTETIZADA** | **Máxima** (SDK Python + CLI + REST/WS + MCP + Skill nativo) | **Máxima** (operaciones atómicas y pipelines autónomos completos) | **Muy Alta** (multipista V/A/S, historial undo/redo, keyframes, autosave) | **Máxima** (arquitectura 100% modular diseñada para el agente) | **Muy Alto** (FFmpeg NVENC en RTX 5050 + `libx264` fallback + `faster-whisper`) | Python 3.12 (`uv`), Node.js, FFmpeg portable dentro del proyecto | **MIT** (código propio) + librerías permisivas (MIT/BSD/Apache) + FFmpeg binary GPLv3 aislado | Requiere construir e integrar cada módulo cuidadosamente y validar todo de extremo a extremo. |

---

## 4. Decisión Técnica y Síntesis Arquitectónica

**Decisión:** Construir **AI Video Studio** como una plataforma local-first diseñada a medida para Antigravity, **sintetizando los mejores patrones probados** de los repositorios investigados:

1. **De `MakeMyClip/editor`:** Arquitectura de **superficies múltiples sincronizadas** (SDK Python, CLI, servidor MCP, Skill y GUI web local operando sobre el mismo motor).
2. **De `KyaniteLabs/kinocut`:** Validación estricta *fail-closed* antes del renderizado y **puertas de verificación de integridad** automáticas (`ffprobe` + comprobación de duración, resolución, streams A/V y ausencia de corrupción).
3. **De `Mnehmos/mnehmos.ffmpeg-llm.mcp`:** **Timeline JSON determinista como Fuente Única de Verdad**, compilado automáticamente a grafos `FFmpeg -filter_complex` sin comandos ad-hoc frágiles.
4. **De `RychagovSergey/intelligent-video-editor`:** Backend **Python FastAPI + WebSocket** conectado a un **estudio React/TypeScript** donde cada acción ejecutada por Antigravity aparece en vivo en la interfaz del usuario.
5. **De `social-media-skills` / `pycaps` / `auto-editor`:** Pipeline local de IA sin servicios de pago:
   - `faster-whisper` local (teniendo en cuenta la limitación conocida de Blackwell / RTX 5050 con `int8` en CUDA: se configura automáticamente `float16` si CUDA está operativo y `cpu/int8` como respaldo seguro).
   - Detección acústica de silencios + recorte automático con márgenes naturales.
   - `PySceneDetect` + análisis de energía audio/movimiento con `OpenCV` y `NumPy/SciPy` para localizar highlights (ideal para gameplays, tutoriales y vlogs).
   - Reencuadre vertical inteligente (`16:9 -> 9:16`) con detección facial/saliencia suavizada y modo **split-screen gameplay + facecam**.
   - Subtítulos estilizados en formato `.ass` (estilo TikTok/Reels palabra por palabra, YouTube limpio, Instagram moderno) renderizados con `libass`.
   - Gráficos/títulos/lower-thirds/intros/outros renderizados en alta definición con `Pillow` (PNG con canal alfa), garantizando soporte impecable para acentos españoles (`á é í ó ú ñ ¡ ¿`) y evitando fallos de escape de fuentes en `drawtext` de Windows.
   - Procesamiento de audio profesional: reducción de ruido (`afftdn` + filtros vocales), normalización EBU R128 (`loudnorm` a -14 LUFS), mezcla multipista y **audio ducking automático** (`sidechaincompress`) para música de fondo.
   - **Hojas de contacto visuales (`storyboard`)**: el estudio puede generar rejillas de fotogramas con marcas de tiempo para que Antigravity "vea" el contenido real del vídeo antes y después de editarlo.
