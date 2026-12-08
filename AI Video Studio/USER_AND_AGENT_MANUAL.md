# Manual de Funcionamiento — AI Video Studio (Usuario Humano y Agente Antigravity)

---

## 1. Inicio Rápido

### Iniciar la Interfaz Gráfica + API REST + WebSocket
Desde la carpeta `ClipAppGemini` en PowerShell:
```powershell
.\launch_studio.ps1 -OpenBrowser
```
O directamente con `uv`:
```powershell
uv run uvicorn ai_video_studio.api.server:app --host 127.0.0.1 --port 8765
```
Abre **`http://127.0.0.1:8765`** en tu navegador. El indicador **`Live`** confirma la sincronización en tiempo real por WebSocket y **`NVENC GPU`** confirma la aceleración por hardware en tu NVIDIA RTX 5050.

---

## 2. Control Autónomo para Antigravity (4 Superficies Programáticas)

### A. Python Automation SDK (`StudioController`)
Control total de bajo nivel (precisión de fotograma) y alto nivel (producción completa de principio a fin):

```python
from ai_video_studio.automation.sdk import StudioController

studio = StudioController()
studio.new_project("Mi Episodio Gameplay", width=1920, height=1080, fps=30)

# 1. Importar carpeta y analizar con IA local (escenas, silencios, sonoridad, highlights)
studio.import_folder("test_assets", auto_analyze=True)

# 2. Montar clips en el timeline multipista
asset_id = next(a.id for a in studio.project.assets.values() if a.media_type == "video")
clip = studio.add_clip(asset_id=asset_id, track_id="v1")

# 3. Edición de precisión y mejora audiovisual
studio.apply_color_grade(clip["id"], preset="gaming_hdr")
studio.apply_effect(clip["id"], "vignette", intensity=0.4)
studio.adjust_audio(clip["id"], denoise=True, normalize=True, target_lufs=-14.0)
studio.generate_subtitles(asset_id=asset_id, preset="youtube_clean")
studio.remove_silences(noise_db=-35.0, min_duration=0.6)
studio.add_intro_outro("intro", title="Mi Episodio", subtitle="AI Video Studio", duration=2.5)
studio.add_intro_outro("outro", title="¡Gracias por ver!", subtitle="Suscríbete", duration=2.5)

# 4. Exportar YouTube 16:9 y verificar integridad con ffprobe
yt = studio.export_video(profile_id="youtube_1080p", burn_subtitles=True)

# 5. Crear clips verticales 9:16 de los mejores momentos para TikTok e Instagram
shorts = studio.generate_vertical_clips_from_highlights(
    asset_id=asset_id,
    profile_ids=["tiktok_vertical", "tiktok_gameplay_split", "instagram_reels"],
    max_clips=2,
)
```

### B. Producción Autónoma de Un Solo Paso (`produce_full_package`)
Responde directamente al flujo completo *"carpeta con vídeos/audios -> análisis -> YouTube -> TikTok e Instagram"*:
```python
report = studio.produce_full_package(
    folder_path="mi_carpeta_gameplay",
    project_name="Gameplay Highlights Ep. 1",
    youtube_profile="youtube_1080p",
    vertical_profiles=["tiktok_vertical", "tiktok_gameplay_split", "instagram_reels"],
    generate_captions=True,
    remove_dead_air=True,
    max_vertical_clips=2,
)
```

### C. CLI con Salida JSON (`studio-cli`)
```powershell
uv run studio-cli hardware
uv run studio-cli list-profiles
uv run studio-cli new-project --name "Tutorial"
uv run studio-cli --project <project_id> import-folder "test_assets" --analyze
uv run studio-cli --project <project_id> instruct "Elimina silencios, genera subtítulos TikTok y mejora el audio"
uv run studio-cli --project <project_id> export --profile youtube_1080p --burn-subtitles
uv run studio-cli produce-package "test_assets" --name "Showcase"
uv run studio-cli storyboard "exports/mi_video.mp4" --frames 9
uv run studio-cli verify "exports/mi_video.mp4"
```

### D. Servidor MCP Nativo (`studio-mcp`)
Compatible con Antigravity, Claude Code, Cursor y cualquier cliente MCP. Si el servidor web (`http://127.0.0.1:8765`) está abierto, el servidor MCP enruta automáticamente las llamadas hacia él para que el usuario humano vea cada edición en directo en la GUI.

Configuración MCP estándar (`stdio`):
```json
{
  "mcpServers": {
    "ai-video-studio": {
      "command": "uv",
      "args": ["--directory", "/path/to/ai-video-studio", "run", "studio-mcp"]
    }
  }
}
```

---

## 3. Guía de los 9 Paneles de la Interfaz Gráfica

1. **Barra Superior y Herramientas:** Nuevo/Guardar/Recuperar proyecto, Deshacer/Rehacer (`Ctrl+Z` / `Ctrl+Y`), Dividir en cabezal, Quitar Silencios, Añadir Texto/Intro, Analizar IA, cambio rápido de formato (`16:9 YT`, `9:16 TT/IG`, `1:1 IG`), estado `NVENC GPU` y `Live`.
2. **Panel Medios (`Medios`):** Subida de archivos, importación de carpetas locales con organización automática por categoría (`gameplay`, `talking_head`, `broll`, `music`, `graphic`), miniaturas y botones rápidos `+ Timeline` y análisis IA.
3. **Monitor de Vista Previa:** Reproducción sincronizada (`Espacio`), vista en vivo de etalonaje/transformaciones, tarjetas Intro/Outro, textos superpuestos, subtítulos palabra por palabra y botón **Guías UI** para comprobar zonas seguras de TikTok/Reels.
4. **Línea de Tiempo Multipista:** Pistas `Video 1`, `Video 2 (B-Roll/PIP)`, `Graphics & Titles`, `Audio 1`, `Audio 2 (Music)`, pistas extra dinámicas, carril de subtítulos, marcadores de escenas y highlights, formas de onda reales y arrastre de clips.
5. **Inspector de Propiedades (`Propiedades`):** Velocidad (`0.25x–4x`), puntos de recorte fuente, color (`cinematic`, `vibrant`, `gaming_hdr`, `warm`, `cool`, `bw`, `vintage` + brillo/contraste/saturación/temperatura), escala/animaciones/transiciones, botón **Reencuadre Inteligente 9:16**, efectos visuales y controles de audio del clip.
6. **Gestión de Subtítulos (`Subtítulos`):** Auto-transcripción local con `faster-whisper`, 5 presets (`tiktok_bold`, `karaoke_highlight`, `youtube_clean`, `instagram_modern`, `cinematic_minimal`), edición de cada bloque y exportación a `.srt`, `.vtt` y `.ass`.
7. **Mezclador de Audio (`Audio`):** Normalización EBU R128 (`-14 LUFS`), Auto-Ducking automático bajo la voz, reducción de ruido global, selector de música de fondo en pista A2 y faders Mute/Solo por pista.
8. **Panel de Exportación (`Exportar`):** 8 perfiles preconfigurados (**YouTube 1080p/60fps/4K**, **TikTok 9:16 / Gameplay Split-Cam**, **Instagram Reels / Stories / Square 1:1**), creador de **perfiles personalizados**, exportación de rango, **exportación multiplataforma por lotes** y cola asíncrona con verificación `ffprobe`.
9. **Consola de Operaciones IA (`Consola IA`):** Barra de instrucciones en lenguaje natural, lista de **Mejores Momentos** con exportación directa a Short 9:16, **Recomendaciones IA** aplicables con 1 clic y registro cronológico en vivo de toda operación.

---

## 4. Recuperación de Proyectos e Interoperabilidad

- Cada modificación guarda automáticamente `projects/<id>/project.json` y crea copias rotatorias en `projects/<id>/autosave/`.
- Ante cualquier corrupción o error, ejecuta `studio.recover_project(project_id)` o pulsa el icono de reloj en la barra superior.
- Usa `studio.export_otio()` para generar un archivo `.otio` estándar (OpenTimelineIO) importable en DaVinci Resolve u otros NLE profesionales.
