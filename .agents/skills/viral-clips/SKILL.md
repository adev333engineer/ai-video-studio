---
name: viral-clips
description: Specialized short-form vertical clip skill for TikTok, Instagram Reels, and YouTube Shorts in AI Video Studio. Evaluates candidate segments with a transparent 5-dimension attention rubric, enforces audio-aware boundaries, applies smart 9:16 reframing, and MANDATES burned-in kinetic subtitles.
---

# Viral Clips Skill — AI Video Studio

Skill nativa de Antigravity especializada en detectar y producir clips verticales (9:16) de alto ritmo para **TikTok**, **Instagram Reels** y **YouTube Shorts**.

> **Adaptación arquitectónica:** Adapta la metodología de evaluación multi-criterio y edición en lotes de skills como *AgriciDaniel/claude-shorts* y *BusyBee3333/viral-video-edit-skills* directamente al motor de AI Video Studio. **Política de honestidad:** la puntuación estima retención y gancho audiovisual mediante heurísticas observables; nunca promete viralidad garantizada.

## Rúbrica de evaluación de 5 dimensiones (0–100)

Cada segmento candidato se puntúa con trazabilidad completa en:
1. **Hook Strength (0–25):** impacto visual/sonoro en los primeros 1.5–3 segundos.
2. **Pacing & Energy (0–20):** ritmo de corte, variación de energía RMS y densidad de acción.
3. **Emotional / Action Peak (0–25):** clímax, gritos/reacciones, explosiones o jugadas decisivas.
4. **Narrative Completeness (0–15):** inicio comprensible y remate claro sin corte abrupto.
5. **Visual Clarity 9:16 (0–15):** nitidez, contraste y encuadre adecuado para móvil.

## Regla Obligatoria de Subtítulos

> **OBLIGATORIO:** Todo clip vertical exportado para **TikTok** o **Instagram Reels/Stories** **DEBE** llevar subtítulos quemados sincronizados (por ejemplo `hormozi_pop`, `gaming_neon`, `mrbeast_impact` o `tiktok_bold`). Si no existen subtítulos en el proyecto, la skill los genera automáticamente o invoca `advanced_subtitles` antes de exportar.

## Cómo invocarla desde Antigravity

### Python SDK
```python
res = studio.run_skill(
    "viral_clips",
    asset_id=None,
    clip_duration=15.0,
    max_clips=2,
    subtitle_preset="hormozi_pop",  # hormozi_pop | gaming_neon | mrbeast_impact | tiktok_bold
    versions=["tiktok_vertical", "instagram_reels"],
    reframe_mode="blur_bg",         # smart_reframe | gameplay_split | blur_bg | fill
    add_hook_banner=True,
    hook_text="MIRA ESTE MOMENTO",
    export_files=True,
)
```

### CLI
```powershell
uv run studio-cli --project <project_id> run-skill viral_clips --params '{"max_clips":2,"subtitle_preset":"hormozi_pop","export_files":true}'
```

### MCP / REST API
- MCP: `studio_run_skill(skill_id="viral_clips", params={...})`
- REST: `POST /api/skills/viral_clips/run`

## Verificación post-exportación

1. Comprobar que el audio dura el 100% del clip exportado (sin silencios inesperados al final en montajes multiclip).
2. Revisar el storyboard final con `read_file` para confirmar zonas seguras de TikTok/Reels (top 12%, bottom 22%, right 16%).
