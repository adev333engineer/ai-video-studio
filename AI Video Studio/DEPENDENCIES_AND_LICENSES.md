# Dependencias, Requisitos, Seguridad y Licencias

Todas las dependencias se instalan de forma **100% aislada dentro del directorio del proyecto** (`.venv`, `frontend/node_modules`, `tools/ffmpeg`). No se modifican variables de entorno del sistema, registro de Windows ni archivos fuera de `ClipAppGemini`.

## 1. Requisitos del Sistema

- **SO:** Windows 10/11 x64
- **Python:** 3.12 (gestionado localmente vía `uv` en `.venv`)
- **Node.js:** 20+ (instalado v26.13.1 para compilar el frontend Vite/React)
- **GPU (Opcional, recomendada):** NVIDIA con NVENC (detectada RTX 5050 Laptop 8 GB VRAM) — fallback automático a CPU.

## 2. Inventario de Dependencias y Licencias

### Motor Multimedia Portable
| Componente | Origen Oficial | Ubicación Local | Licencia | Propósito |
| :--- | :--- | :--- | :--- | :--- |
| **FFmpeg & FFprobe** (Release Essentials static win64) | `gyan.dev` (mantenedor oficial listado en `ffmpeg.org`) | `tools/ffmpeg/bin/` | **GPLv3** (binario independiente invocado por subproceso) | Decodificación, filtrado `-filter_complex`, `libass`, `xfade`, `loudnorm`, `afftdn`, `h264_nvenc` / `libx264`. |

### Backend Python (`.venv`, gestionado con `uv`)
| Paquete | Licencia | Propósito |
| :--- | :--- | :--- |
| `fastapi` | MIT | Servidor REST y WebSocket de sincronización en tiempo real. |
| `uvicorn[standard]` | BSD-3-Clause | Servidor ASGI local. |
| `pydantic` | MIT | Validación estricta de esquemas de timeline, API y herramientas de IA. |
| `python-multipart` | Apache-2.0 | Carga de archivos multimedia desde la GUI/API. |
| `mcp` | MIT | Servidor oficial Model Context Protocol (MCP) para Antigravity/Claude/Cursor. |
| `numpy` | BSD-3-Clause | Análisis numérico de audio, envolventes RMS y cálculo de trayectorias. |
| `scipy` | BSD-3-Clause | Suavizado de señales, detección de picos de energía y reencuadre estable. |
| `pillow` | MIT-CMU | Renderizado de gráficos RGBA (títulos, lower-thirds, intros/outros, *storyboards*). |
| `opencv-python-headless` | Apache-2.0 | Detección facial (Haar), flujo/movimiento y saliencia para reencuadre 9:16 y highlights. |
| `scenedetect` | BSD-3-Clause | Detección precisa de cambios de escena basada en contenido. |
| `faster-whisper` | MIT | Transcripción local de voz a texto con marcas de tiempo por palabra (CTranslate2). |
| `httpx` | BSD-3-Clause | Cliente HTTP para pruebas de integración y automatización remota. |
| `pytest` | MIT | Suite de pruebas unitarias, de integración y extremo a extremo. |

### Frontend (`frontend/node_modules`)
| Paquete | Licencia | Propósito |
| :--- | :--- | :--- |
| `react`, `react-dom` | MIT | Interfaz de estudio interactiva. |
| `typescript` | Apache-2.0 | Tipado estático del cliente y sincronización de esquemas. |
| `vite` | MIT | Compilación rápida y servidor de desarrollo. |
| `tailwindcss` | MIT | Sistema de diseño oscuro profesional estilo NLE. |
| `lucide-react` | ISC | Iconografía técnica de edición audiovisual. |

## 3. Notas de Seguridad

- El servidor escucha exclusivamente en `127.0.0.1` (solo acceso local).
- Todas las invocaciones a FFmpeg utilizan **listas de argumentos (`subprocess.run([...], shell=False)`)**, evitando cualquier riesgo de inyección de comandos.
- Las rutas de archivos son validadas y normalizadas antes de leer o escribir.
- No se envían vídeos, audios ni credenciales a servidores externos; toda la IA opera localmente.
