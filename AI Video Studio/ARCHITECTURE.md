# Arquitectura Técnica — AI Video Studio

## 1. Visión General

**AI Video Studio** es un estudio de edición audiovisual no lineal (NLE) **AI-First**: cada capacidad existe primero como una operación determinista, tipada y verificable dentro del núcleo Python (`ai_video_studio`), y se expone de manera uniforme por **cinco superficies**:

```mermaid
flowchart TB
    subgraph Surfaces["Superficies de Control (100% Sincronizadas)"]
        AGENT["Antigravity / Agentes IA"]
        MCP["MCP Server (stdio)"]
        SDK["Python Automation SDK"]
        CLI["CLI JSON (studio-cli)"]
        GUI["Studio Web GUI (React + TS)"]
    end

    subgraph API["Capa de Servicio"]
        FASTAPI["FastAPI REST + WebSocket Live Sync"]
        JOBS["Background Job Queue & Batch Runner"]
    end

    subgraph Core["Núcleo Modular (backend/ai_video_studio)"]
        TL["core: Timeline Engine + Undo/Redo + Autosave"]
        VID["video: FFprobe + Filtergraph Compiler + Pillow Graphics + ASS Subtitles"]
        AUD["audio: Silence Detect + Denoise + Loudnorm + Ducking + Waveforms"]
        AI["ai: faster-whisper + Scene/Highlight Detector + Smart Reframe + NL Planner"]
        EXP["export: Platform Profiles (YT/TT/IG/Custom) + Verifier"]
    end

    subgraph Runtime["Motores Locales"]
        FFMPEG["FFmpeg / FFprobe Portable (NVENC RTX 5050 + libx264)"]
        CV["OpenCV + PySceneDetect + NumPy/SciPy"]
        WHISPER["faster-whisper (CTranslate2 Local)"]
    end

    AGENT --> MCP
    AGENT --> SDK
    AGENT --> CLI
    GUI <--> FASTAPI
    MCP --> SDK
    CLI --> SDK
    SDK --> TL
    FASTAPI --> SDK
    FASTAPI --> JOBS
    TL --> VID
    TL --> AUD
    TL --> AI
    JOBS --> EXP
    EXP --> VID
    VID --> FFMPEG
    AUD --> FFMPEG
    AI --> CV
    AI --> WHISPER
```

---

## 2. Módulos Independientes

| Módulo | Ruta | Responsabilidad |
| :--- | :--- | :--- |
| **Motor de Edición (`core`)** | `backend/ai_video_studio/core/` | Esquemas Pydantic v2 del proyecto, pistas (`video`, `overlay`, `audio`, `subtitle`), clips, efectos, transiciones, animaciones, pila de historial (`undo`/`redo`), autoguardado, recuperación ante cierres, registro de operaciones y organización inteligente de recursos. |
| **Procesamiento de Vídeo (`video`)** | `backend/ai_video_studio/video/` | Inspección `ffprobe`, generación de miniaturas y *storyboards* visuales, renderizado de títulos/intros/outros/lower-thirds con Pillow RGBA, generador de subtítulos SRT/VTT/ASS estilizados y compilador determinista de grafos `FFmpeg -filter_complex` con soporte NVENC y fallback CPU. |
| **Procesamiento de Audio (`audio`)** | `backend/ai_video_studio/audio/` | Detección de silencios y pausas, medición de sonoridad LUFS/RMS, extracción de formas de onda para la GUI, reducción de ruido (`afftdn`), normalización EBU R128 (`loudnorm`), fundidos y mezcla multipista con *auto-ducking* (`sidechaincompress`). |
| **Inteligencia Artificial (`ai`)** | `backend/ai_video_studio/ai/` | Transcripción local con `faster-whisper` (marcas de tiempo por palabra), detección de cambios de escena (`PySceneDetect`/OpenCV), detección multimodal de *highlights* (picos de energía de audio + movimiento visual + ritmo), clasificación automática de medios, recomendaciones de edición, reencuadre vertical inteligente (`16:9 -> 9:16` con seguimiento facial/saliencia y modo *gameplay split-cam*) y planificador de lenguaje natural. |
| **Exportación y Perfiles (`export`)** | `backend/ai_video_studio/export/` | Perfiles preconfigurados para **YouTube** (1080p/4K 16:9), **TikTok** (9:16), **Instagram** (Reels, Stories, 1:1) y perfiles personalizados persistentes; cola de renderizado en segundo plano, exportación de rangos, exportación multiversión/lotes y verificador automático de integridad post-exportación. |
| **Automatización y MCP (`automation`)** | `backend/ai_video_studio/automation/` | `StudioController` (API de alto y bajo nivel), CLI con salida JSON y servidor MCP estándar (`mcp.server.fastmcp`) listo para conectar con Antigravity o cualquier cliente MCP. |
| **API REST + WS (`api`)** | `backend/ai_video_studio/api/` | Endpoints HTTP para todas las operaciones, streaming de archivos multimedia/miniaturas/previews, WebSocket de sincronización en vivo y servidor de la aplicación web. |
| **Interfaz Gráfica (`frontend`)** | `frontend/` | SPA React 19 + TypeScript + Vite + Tailwind CSS con los 9 paneles funcionales: Media Bin, Monitor de Vista Previa, Timeline Multipista interactivo, Inspector de Propiedades, Barra de Herramientas, Editor de Subtítulos, Mezclador de Audio, Panel de Exportación y Consola de Operaciones de IA. |

---

## 3. Modelo de Datos del Proyecto (JSON Source of Truth)

Cada proyecto se persiste en `projects/<project_id>/project.json` con copias de autoguardado en `projects/<project_id>/autosave/` e historial de operaciones:

- **`settings`**: resolución (`width`, `height`), `fps`, `sample_rate`, color de fondo, plataforma destino.
- **`assets`**: inventario tipado de vídeos, audios e imágenes con metadatos `ffprobe`, categoría automática (`gameplay`, `talking_head`, `broll`, `music`, `sfx`, `image`), miniaturas, forma de onda, escenas detectadas, silencios y transcripción con palabras sincronizadas.
- **`tracks`**: lista ordenada de pistas (`video`, `overlay`, `audio`, `subtitle`) con volumen, mute, solo y bloqueo.
- **`clips`**: elementos ubicados en una pista (`timeline_start`, `source_start`, `source_end`, `speed`, `transform`, `crop`, `color_grade`, `effects`, `animation`, `transition_in`, `transition_out`, `audio_settings`, `text_overlay`).
- **`subtitles`**: lista de cues sincronizados (`start`, `end`, `text`, `words[]`) + estilo global (`tiktok_bold`, `karaoke_highlight`, `youtube_clean`, `instagram_modern`, `cinematic_minimal`).
- **`markers`**: marcadores de escena, highlights y capítulos de YouTube.
- **`operation_log`**: auditoría cronológica de toda acción (origen: `agent`, `api`, `cli`, `mcp`, `gui`).

---

## 4. Principios de Determinismo y Seguridad

1. **No destructivo**: los archivos fuente jamás se sobrescriben; toda edición modifica el modelo de timeline y se renderiza en `exports/`.
2. **Validación previa**: cada operación verifica existencia de recursos, límites de tiempo (`0 <= source_start < source_end <= duration`), rangos de velocidad/volumen y colisiones.
3. **Respaldo de hardware**: si `h264_nvenc` falla por drivers/resolución/formato, el renderizador conmuta automáticamente a `libx264` sin abortar el flujo.
4. **Verificación obligatoria**: cada archivo exportado pasa por `verify_media_integrity()` (`ffprobe`), validando streams, duración real, resolución, FPS y sincronía A/V.
