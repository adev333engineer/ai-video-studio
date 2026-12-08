# Hoja de Ruta y Futuras Mejoras (ROADMAP) — AI Video Studio

## Corto Plazo (v1.1)
1. **Edición directa basada en texto (Transcript-Driven Editing):** Seleccionar y borrar palabras/frases en el panel de subtítulos para recortar automáticamente esos segmentos de vídeo y audio en la línea de tiempo (patrón *Descript / MakeMyClip*).
2. **Previsualización multipista compositada en Canvas/WebCodecs:** Renderizar transiciones `xfade` y pistas `V2` PIP en tiempo real dentro del monitor sin esperar al export final.
3. **Asas visuales de recorte (*trim handles*) arrastrables** en los extremos izquierdo y derecho de cada clip del Timeline.
4. **Detector facial ONNX YuNet (`cv2.FaceDetectorYN`):** Descarga opcional del modelo ligero `face_detection_yunet.onnx` (230 KB) para seguimiento facial de ultra alta precisión en OpenCV 5.x.

## Mediano Plazo (v1.2)
5. **Integración opcional multimodal con Gemini API:** Módulo enchufable en `ai/` para análisis semántico profundo de clips largos, generación de guiones, títulos SEO para YouTube y ganchos virales manteniendo 100% de operación offline por defecto.
6. **Biblioteca de plantillas animadas y gráficos SVG/Lottie:** Lower-thirds animados, contadores, flechas de énfasis, barras de progreso virales y subtítulos con emojis contextuales.
7. **Generación automática de miniaturas (Thumbnails) para YouTube:** Extracción del mejor fotograma expresivo + composición tipográfica de alto contraste.
8. **Separación de pistas de audio (Demucs / vocal isolation):** Separar voz de sonido del juego en grabaciones con una sola pista estéreo.

## Largo Plazo (v2.0)
9. **Empaquetado opcional de escritorio (Tauri / WebView2):** Ejecutable nativo ligero para abrir el estudio con doble clic manteniendo exactamente el mismo backend Python/MCP.
10. **Sistema de plugins comunitarios:** Registro dinámico de nuevos filtros FFmpeg, perfiles de plataformas emergentes (Twitch Clips, YouTube Shorts dedicados, X/LinkedIn) y flujos de trabajo especializados.
