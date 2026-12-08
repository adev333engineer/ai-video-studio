---
name: advanced-subtitles
description: Dynamic kinetic subtitles skill for AI Video Studio. Provides 9 creator-grade styles (Hormozi Pop, Gaming Neon, MrBeast Impact, Iman Clean, TikTok Bold, Karaoke Highlight, etc.), spring bounce ASS animations, automatic power-word keyword emphasis, mobile safe-zone placement, and SRT/VTT/ASS export.
---

# Advanced Subtitles Skill — AI Video Studio

Skill nativa de Antigravity para generar, estilizar y animar subtítulos dinámicos de alto impacto (inspirada en *pycaps* y presets de creadores modernos, renderizada nativamente con `libass` en FFmpeg sin dependencias de navegador).

## Presets de creadores disponibles (9 estilos)

| Preset | Estilo visual | Ideal para |
|---|---|---|
| `hormozi_pop` | Blanco + Amarillo neón + énfasis verde + rebote elástico, 3 palabras/línea | TikTok, Reels, Shorts de alto ritmo |
| `gaming_neon` | Cian eléctrico + Magenta + rebote elástico + contorno marcado | Gameplays, clips de esports y clutch |
| `mrbeast_impact` | Blanco extra bold + Amarillo + contorno grueso de alto contraste | YouTube, Shorts de entretenimiento |
| `iman_clean` | Tipografía limpia elegante, sin mayúsculas forzadas, alto aire visual | Ensayos, storytelling, podcast |
| `tiktok_bold` | Clásico viral palabra a palabra | TikTok y Reels generales |
| `karaoke_highlight` | Resaltado continuo estilo karaoke | Vídeos musicales y dinámicos |
| `instagram_modern` | Caja translúcida limpia adaptada a zona segura móvil | Reels y Stories |
| `youtube_clean` | Subtítulo clásico legible para formato horizontal | Tutoriales y YouTube largo |
| `cinematic_minimal` | Minimalista discreto en parte inferior | Documentales y cine |

## Funciones avanzadas

- **Animación ASS Spring Bounce:** escala animada `\t(\fscx\fscy)` al aparecer cada frase/palabra.
- **Énfasis automático en palabras clave (`keyword_emphasis=True`):** resalta automáticamente términos de impacto (`clutch`, `insane`, `perfect`, `epic`, `victoria`, `brutal`, `cuidado`, etc.) o palabras personalizadas (`custom_keywords`).
- **Zonas seguras:** ajusta márgenes verticales para que la UI de TikTok/Reels nunca tape el texto.
- **Transcripción multimodal opcional:** si el audio de juego tiene explosiones muy fuertes donde Whisper pierde palabras, extraer `.mp3`, escucharlo con `read_file` y cargar las líneas exactas con `studio.set_subtitles(...)`.

## Cómo invocarla desde Antigravity

### Python SDK
```python
res = studio.run_skill(
    "advanced_subtitles",
    preset="gaming_neon",
    language="es",
    model_size="base",
    keyword_emphasis=True,
    bounce_animation=True,
    max_words_per_cue=3,
    export_formats=["ass", "srt"],
)
```

### CLI
```powershell
uv run studio-cli --project <project_id> run-skill advanced_subtitles --params '{"preset":"hormozi_pop","keyword_emphasis":true,"bounce_animation":true}'
```

### MCP / REST API
- MCP: `studio_run_skill(skill_id="advanced_subtitles", params={...})`
- REST: `POST /api/skills/advanced_subtitles/run`
