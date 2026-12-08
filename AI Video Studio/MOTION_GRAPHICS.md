# Arquitectura de Motion Graphics y Diseño Sonoro — AI Video Studio

## 1. Filosofía: Gráficos Animados Desde Cero Mediante Código

En lugar de descargar plantillas rígidas o depender de navegadores headless pesados, **AI Video Studio** integra un **Motor Procedural de Motion Graphics (`backend/ai_video_studio/motion/`)** capaz de generar animaciones frame a frame con canal alfa real (`RGBA`), física de resortes y sistemas de partículas, e inyectarlas directamente como clips editables en la línea de tiempo multipista.

---

## 2. Arquitectura del Pipeline de Renderizado RGBA

```mermaid
flowchart LR
    SPEC["MotionGraphicSpec (Tipo + Parámetros Editables)"] --> PHYS["physics.py (Hooke Spring + Easings + Partículas)"]
    PHYS --> DRAW["generators.py (Pillow RGBA + Glow Gaussiano)"]
    DRAW --> PIPE["Pipe en memoria (rawvideo RGBA 30/60fps)"]
    PIPE --> ENC["FFmpeg qtrle (.mov RGBA sin pérdida)"]
    ENC --> TL["TimelineEngine (Clip tipo motion_graphic en pista OV1)"]
    SPEC --> SFX["sfx.py (Síntesis WAV 48kHz sincronizada en pista SFX)"]
    TL & SFX --> COMP["TimelineRenderer (overlay alfa + VFX cámara + NVENC)"]
```

- **Sin archivos intermedios masivos:** cada frame RGBA se transmite por `stdin` en memoria (`image.tobytes()`) hacia FFmpeg.
- **Códec `qtrle` (QuickTime Animation RGBA):** preserva transparencia exacta y bordes nítidos a 30–60 fps y se codifica ~25× más rápido que VP9 alpha.
- **Sincronización milimétrica:** al crear un evento de impacto (p. ej. `"PERFECT TIMING"` en `t = 4.2s`), el motor coloca simultáneamente el clip `motion_graphic` en `ov1`, el efecto de cámara (`camera_shake` / `impact_flash` / `glitch`) en el clip base de `v1` y el sonido sintetizado (`impact_boom` / `whoosh`) en la pista de audio en `t = 4.2s`.

---

## 3. Catálogo Completo de Motion Graphics (5 Categorías)

### 1. Text Motion Graphics
- **`impact_title`**: Texto de alto impacto (ej. *"PERFECT TIMING"*, *"CLUTCH!"*) con entrada por física de resorte (*overshoot*), onda expansiva radial, partículas chispeantes y destello de resplandor.
- **`kinetic_typography`**: Palabras que aparecen secuencialmente con rebote elástico y resaltado en color de acento.
- **`beat_pulse_text`**: Texto que late sincronizado al BPM o a una lista de timestamps de *beats* musicales.

### 2. Gameplay Motion Graphics
- **`kill_notification`**: Notificación estilo *esports/FPS* deslizante con icono de acción, barra de acento, destello de barrido y salida suave.
- **`health_bar_hud`**: Barra de vida / jefe personalizada con drenaje animado de daño, retardo de barra fantasma y parpadeo crítico.
- **`score_counter`**: Contador numérico animado con interpolación suave (*count-up*) y rebote al alcanzar el valor final.
- **`victory_banner`**: Emblema animado de victoria/derrota con barrido luminoso, bandas geométricas y partículas ascendentes.

### 3. Dynamic Effects (Overlays RGBA + VFX Nativos FFmpeg)
- **Overlays procedurales:** `particle_burst` (explosión de chispas/confeti/anillo de choque), `impact_flash` (destello radial), `animated_mask_reveal` (máscara animada circular/diagonal).
- **VFX nativos sobre el vídeo en `renderer.py`:** `camera_shake` (sacudida matemática de cámara acotada a `[start, end]`), `glitch` (aberración cromática `rgbashift` + pulso de distorsión), `impact_flash` (pico de exposición `eq`), `cinematic_bars` (barras anamórficas 2.39:1), `bloom_glow` y `speed_ramp` (curva dinámica de velocidad con audio sincronizado).

### 4. Informational Graphics
- **`stat_bar_chart`**: Gráfico de barras / ranking animado con crecimiento por resorte y etiquetas numéricas.
- **`comparison_card`**: Tarjeta comparativa animada lado a lado (`A vs B` / `Antes vs Después`).
- **`animated_callout`**: Línea guía animada con anillo pulsante en el punto objetivo y caja explicativa desplegable.

### 5. Cinematic Graphics
- **`cinematic_intro`**: Intro multicapa animada con línea central expansiva, revelado de título/subtítulo y partículas *bokeh*.
- **`cinematic_outro`**: Pantalla de cierre animada con botón/insignia CTA pulsante.
- **`animated_lower_third`**: Rótulo inferior profesional con barra lateral por resorte y texto deslizante con máscara.
- **`logo_reveal`**: Animación de cualquier logotipo PNG importado con escala elástica, anillo de luz y barrido brillante diagonal.

---

## 4. Diseño Sonoro Procedural Integrado (`motion/sfx.py`)

Genera efectos de sonido estéreo 48 kHz WAV al vuelo (100% libres de derechos, sin descargas):
- `impact_boom`, `whoosh`, `riser`, `hitmarker`, `glitch_zap`, `pop`, `victory_chime`.

---

## 5. Ejemplo de Uso Directo (Caso *"PERFECT TIMING"*)

```python
studio.add_impact_moment(
    text="PERFECT TIMING",
    subtitle_text="¡JUGADA MAESTRA!",
    timeline_start=4.2,
    duration=2.4,
    clip_id=main_clip_id,
    accent_color="#FACC15",
    particles=True,
    camera_shake=True,
    impact_flash=True,
    sfx="impact_boom",
)
```
En una sola llamada genera el Motion Graphic RGBA con física de resorte y partículas, aplica sacudida de cámara y destello sobre el clip principal en `t = 4.2s`, sincroniza el `impact_boom` en la pista SFX y queda listo para previsualizar o renderizar.
