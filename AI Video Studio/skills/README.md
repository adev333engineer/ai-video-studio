# Ecosistema de Skills Especializadas — AI Video Studio (v2.0)

Este directorio centraliza el catálogo de skills investigadas, adaptadas e implementadas de forma **100% ejecutable** dentro de **AI Video Studio** para Antigravity.

## Skills Activas (Código Python + Playbook Antigravity)

| ID de Skill | Categoría | Módulo Ejecutable | Playbook Antigravity (`SKILL.md`) |
|---|---|---|---|
| `gameplay_editing` | Edición narrativa de gameplays | [gameplay_editing.py](../../backend/ai_video_studio/skills/gameplay_editing.py) | [SKILL.md](../../.agents/skills/gameplay-editing/SKILL.md) |
| `viral_clips` | Clips verticales 9:16 (TikTok / Reels / Shorts) | [viral_clips.py](../../backend/ai_video_studio/skills/viral_clips.py) | [SKILL.md](../../.agents/skills/viral-clips/SKILL.md) |
| `youtube_longform` | Vídeos largos de YouTube con capítulos | [youtube_longform.py](../../backend/ai_video_studio/skills/youtube_longform.py) | [SKILL.md](../../.agents/skills/youtube-longform/SKILL.md) |
| `cinematic_editing` | Montaje cinematográfico y sync a beats | [cinematic_editing.py](../../backend/ai_video_studio/skills/cinematic_editing.py) | [SKILL.md](../../.agents/skills/cinematic-editing/SKILL.md) |
| `advanced_subtitles` | Subtítulos cinéticos (9 presets de creadores) | [advanced_subtitles.py](../../backend/ai_video_studio/skills/advanced_subtitles.py) | [SKILL.md](../../.agents/skills/advanced-subtitles/SKILL.md) |
| `motion-graphics` *(motor transversal)* | 17 Motion Graphics RGBA + 7 SFX + 6 VFX dinámicos | [generators.py](../../backend/ai_video_studio/motion/generators.py) | [SKILL.md](../../.agents/skills/motion-graphics/SKILL.md) |

## Orquestación Multi-Skill

El `SkillOrchestrator` ([base.py](../../backend/ai_video_studio/skills/base.py)) permite encadenar múltiples skills compartiendo el mismo `Project`, `TimelineEngine`, `MotionGraphicsEngine`, subtítulos y artefactos intermedios:

```python
from ai_video_studio.automation.sdk import StudioController

studio = StudioController()
report = studio.orchestrate_skills(
    goal="Edita este gameplay en estilo hype con subtítulos gaming_neon y genera clips 9:16",
    skill_ids=["gameplay_editing", "advanced_subtitles", "viral_clips"],
)
```

Consulta [SKILLS_RESEARCH.md](../SKILLS_RESEARCH.md) y [SKILLS_INTEGRATION.md](../SKILLS_INTEGRATION.md) para ver el análisis de repositorios OSS de Claude/GitHub y el mapa de adaptación arquitectónica.
