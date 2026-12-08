---
name: youtube-longform
description: Structured long-form YouTube editing skill for AI Video Studio. Builds Cold Open hooks, chapters with ready-to-paste YouTube timestamps, silence removal, B-roll cutaways, lower-thirds, stat callouts, auto-ducked background music, and CTA outros.
---

# YouTube Long-Form Skill — AI Video Studio

Skill nativa de Antigravity para producir vídeos estructurados de YouTube (tutoriales, documentales, reseñas, análisis y gameplays largos) con retención sostenida.

## Estructura audiovisual generada

1. **Cold Open (0–8s):** extrae el mejor momento pico del metraje como gancho inicial antes de la intro.
2. **Intro / Title Card:** animación `cinematic_intro` con identidad del proyecto.
3. **Capítulos automáticos:** segmenta por cambios de escena/energía, inserta marcadores `chapter`, crea lower-thirds animados (`animated_lower_third`) y devuelve un bloque de **timestamps listos para la descripción de YouTube** (`00:00 Intro`, `00:15 ...`).
4. **Limpieza de ritmo:** elimina pausas largas con `remove_silences` manteniendo subtítulos sincronizados.
5. **B-Roll y Gráficos informativos:** intercala B-roll del bin `broll` en `v2` y gráficos `animated_callout` / `stat_bar_chart`.
6. **Mezcla profesional:** música en `a2` con **Auto-Ducking** (`sidechaincompress`) bajo la voz y normalización a **-14 LUFS**.
7. **Outro + CTA:** `cinematic_outro` con llamada a la acción.

## Cómo invocarla desde Antigravity

### Python SDK
```python
res = studio.run_skill(
    "youtube_longform",
    add_cold_open=True,
    cold_open_duration=3.0,
    add_intro=True,
    add_outro=True,
    remove_dead_air=True,
    insert_broll=True,
    add_music_with_ducking=True,
    color_preset="vibrant",
    transition_type="dissolve",
)
print(res["artifacts"]["youtube_chapters_text"])
```

### CLI
```powershell
uv run studio-cli --project <project_id> run-skill youtube_longform --params '{"add_cold_open":true,"add_intro":true,"add_outro":true}'
```

### MCP / REST API
- MCP: `studio_run_skill(skill_id="youtube_longform", params={...})`
- REST: `POST /api/skills/youtube_longform/run`
