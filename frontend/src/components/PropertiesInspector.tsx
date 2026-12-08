import React from 'react'
import { Sliders, Sparkles, Wand2 } from 'lucide-react'
import type { Clip } from '../types/studio'

interface PropertiesInspectorProps {
  clip: Clip | null
  onUpdateClip: (clipId: string, patch: Record<string, any>) => void
  onAddEffect: (clipId: string, effectType: string, intensity: number) => void
  onAutoReframe: (clipId: string) => void
}

const COLOR_PRESETS = [
  'none',
  'cinematic',
  'cinematic_teal_orange',
  'noir_contrast',
  'golden_hour',
  'cyberpunk_neon',
  'vintage_35mm',
  'vibrant',
  'gaming_hdr',
  'warm',
  'cool',
  'bw',
  'vintage',
]
const TRANSITIONS = ['none', 'fade', 'fadeblack', 'dissolve', 'wipeleft', 'wiperight', 'slideleft', 'slideright', 'circleopen', 'zoomin', 'pixelize']
const ANIMATIONS = ['none', 'zoom_in', 'zoom_out', 'ken_burns', 'pan_left', 'pan_right', 'punch_in', 'smart_reframe']
const EFFECTS = [
  'camera_shake',
  'impact_flash',
  'glitch',
  'cinematic_bars',
  'bloom_glow',
  'chromatic_aberration',
  'vignette',
  'sharpen',
  'blur',
  'grain',
  'edge_glow',
  'grayscale',
  'sepia',
  'fade_in',
  'fade_out',
]

export const PropertiesInspector: React.FC<PropertiesInspectorProps> = ({
  clip,
  onUpdateClip,
  onAddEffect,
  onAutoReframe,
}) => {
  if (!clip) {
    return (
      <div className="h-full flex flex-col items-center justify-center p-5 text-center text-slate-500 text-xs">
        <Sliders className="w-7 h-7 mb-2 opacity-40" />
        <p className="font-medium text-slate-300">Inspector de Propiedades</p>
        <p className="mt-1">Selecciona cualquier clip en la línea de tiempo para editar velocidad, color, animaciones, efectos y audio.</p>
      </div>
    )
  }

  return (
    <div className="h-full overflow-y-auto p-3 space-y-3 text-xs">
      {/* Header */}
      <div className="bg-slate-900 border border-slate-800 rounded-lg p-2.5">
        <p className="font-semibold text-slate-100 truncate">{clip.name}</p>
        <p className="text-[10px] font-mono text-slate-400 mt-0.5">
          {clip.timeline_start.toFixed(2)}s → {clip.timeline_end.toFixed(2)}s ({clip.duration.toFixed(2)}s) · {clip.clip_type}
        </p>
      </div>

      {/* Speed & Timing */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-2.5 space-y-2">
        <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Tiempo y Velocidad</p>
        <div className="flex items-center gap-2">
          <span className="text-slate-300 w-16">Velocidad</span>
          <input
            type="range"
            min={0.25}
            max={4}
            step={0.05}
            value={clip.speed}
            onChange={(e) => onUpdateClip(clip.id, { speed: Number(e.target.value) })}
            className="flex-1 accent-indigo-500"
          />
          <span className="font-mono w-10 text-right">{clip.speed.toFixed(2)}x</span>
        </div>
        <div className="grid grid-cols-2 gap-2">
          <label className="text-[10px] text-slate-400">
            Inicio fuente (s)
            <input
              type="number"
              step={0.1}
              min={0}
              defaultValue={clip.source_start}
              onBlur={(e) => onUpdateClip(clip.id, { source_start: Math.max(0, Number(e.target.value)) })}
              className="mt-0.5 w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-slate-100"
            />
          </label>
          <label className="text-[10px] text-slate-400">
            Fin fuente (s)
            <input
              type="number"
              step={0.1}
              min={0.1}
              defaultValue={clip.source_end}
              onBlur={(e) => onUpdateClip(clip.id, { source_end: Math.max(clip.source_start + 0.1, Number(e.target.value)) })}
              className="mt-0.5 w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-slate-100"
            />
          </label>
        </div>
      </div>

      {/* Motion Graphic Details if Motion Graphic Clip */}
      {clip.motion_graphic && (
        <div className="bg-slate-900/90 border border-fuchsia-500/40 rounded-lg p-2.5 space-y-2">
          <div className="flex items-center justify-between">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-fuchsia-300">Motion Graphic (RGBA)</p>
            <span className="text-[10px] font-mono text-slate-400">{clip.motion_graphic.graphic_type}</span>
          </div>
          <div className="rounded overflow-hidden border border-slate-800 bg-black/80 aspect-video flex items-center justify-center">
            <img
              src={`/api/motion/preview/${clip.id}`}
              alt={clip.name}
              className="w-full h-full object-contain"
            />
          </div>
          <div className="text-[11px] space-y-0.5 text-slate-300">
            <p className="font-semibold text-white">{clip.motion_graphic.title || 'Sin título'}</p>
            {clip.motion_graphic.subtitle && <p className="text-slate-400 text-[10px]">{clip.motion_graphic.subtitle}</p>}
            <p className="text-[10px] text-slate-500 font-mono">
              Posición: {clip.motion_graphic.position} · Partículas: {clip.motion_graphic.particles ? 'Sí' : 'No'}
            </p>
          </div>
        </div>
      )}

      {/* Text Overlay Controls if Text/Intro/Outro */}
      {clip.text_overlay && (
        <div className="bg-slate-900/80 border border-emerald-500/30 rounded-lg p-2.5 space-y-2">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-emerald-300">Texto y Título</p>
          <input
            defaultValue={clip.text_overlay.text}
            onBlur={(e) => onUpdateClip(clip.id, { text_overlay: { text: e.target.value } })}
            className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-slate-100"
            placeholder="Título principal"
          />
          <input
            defaultValue={clip.text_overlay.subtitle_text}
            onBlur={(e) => onUpdateClip(clip.id, { text_overlay: { subtitle_text: e.target.value } })}
            className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-slate-100"
            placeholder="Subtítulo (opcional)"
          />
          <div className="grid grid-cols-2 gap-2">
            <select
              value={clip.text_overlay.position}
              onChange={(e) => onUpdateClip(clip.id, { text_overlay: { position: e.target.value } })}
              className="bg-slate-950 border border-slate-700 rounded px-2 py-1 text-slate-200"
            >
              {['top', 'center', 'bottom', 'top_left', 'bottom_left'].map((pos) => (
                <option key={pos} value={pos}>
                  {pos}
                </option>
              ))}
            </select>
            <input
              type="color"
              value={clip.text_overlay.accent_color}
              onChange={(e) => onUpdateClip(clip.id, { text_overlay: { accent_color: e.target.value } })}
              className="w-full h-7 bg-slate-950 border border-slate-700 rounded cursor-pointer"
            />
          </div>
        </div>
      )}

      {/* Color Grading */}
      {clip.clip_type !== 'audio' && !clip.text_overlay && (
        <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-2.5 space-y-2">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Color y Etalonaje</p>
          <select
            value={clip.color_grade.preset}
            onChange={(e) => onUpdateClip(clip.id, { color_grade: { preset: e.target.value } })}
            className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-slate-100 capitalize"
          >
            {COLOR_PRESETS.map((p) => (
              <option key={p} value={p}>
                Preset: {p}
              </option>
            ))}
          </select>

          {[
            { key: 'brightness', label: 'Brillo', min: -0.5, max: 0.5, step: 0.02 },
            { key: 'contrast', label: 'Contraste', min: 0.4, max: 2.0, step: 0.05 },
            { key: 'saturation', label: 'Saturación', min: 0.0, max: 2.2, step: 0.05 },
            { key: 'temperature', label: 'Temperatura', min: -0.6, max: 0.6, step: 0.05 },
          ].map((s) => (
            <div key={s.key} className="flex items-center gap-2">
              <span className="w-20 text-slate-400 text-[11px]">{s.label}</span>
              <input
                type="range"
                min={s.min}
                max={s.max}
                step={s.step}
                value={(clip.color_grade as any)[s.key]}
                onChange={(e) => onUpdateClip(clip.id, { color_grade: { [s.key]: Number(e.target.value) } })}
                className="flex-1 accent-violet-500"
              />
              <span className="font-mono text-[10px] w-9 text-right">{Number((clip.color_grade as any)[s.key]).toFixed(2)}</span>
            </div>
          ))}
        </div>
      )}

      {/* Transform, Animation & Transition */}
      {clip.clip_type !== 'audio' && (
        <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-2.5 space-y-2">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Transformación, Animación y Transición
          </p>
          <div className="flex items-center gap-2">
            <span className="w-16 text-slate-400 text-[11px]">Escala</span>
            <input
              type="range"
              min={0.2}
              max={2.5}
              step={0.05}
              value={clip.transform.scale}
              onChange={(e) => onUpdateClip(clip.id, { transform: { scale: Number(e.target.value) } })}
              className="flex-1 accent-sky-500"
            />
            <span className="font-mono text-[10px] w-9 text-right">{clip.transform.scale.toFixed(2)}x</span>
          </div>

          <div className="grid grid-cols-2 gap-1.5">
            <select
              value={clip.animation.type}
              onChange={(e) => onUpdateClip(clip.id, { animation: { type: e.target.value } })}
              className="bg-slate-950 border border-slate-700 rounded px-2 py-1 text-[11px] text-slate-200"
            >
              {ANIMATIONS.map((a) => (
                <option key={a} value={a}>
                  Anim: {a}
                </option>
              ))}
            </select>
            <select
              value={clip.transition_in.type}
              onChange={(e) => onUpdateClip(clip.id, { transition_in: { type: e.target.value, duration: 0.45 } })}
              className="bg-slate-950 border border-slate-700 rounded px-2 py-1 text-[11px] text-slate-200"
            >
              {TRANSITIONS.map((t) => (
                <option key={t} value={t}>
                  Trans: {t}
                </option>
              ))}
            </select>
          </div>

          {clip.clip_type === 'video' && (
            <button
              onClick={() => onAutoReframe(clip.id)}
              className="w-full py-1.5 rounded-md bg-pink-600/20 hover:bg-pink-600/35 border border-pink-500/40 text-pink-200 text-[11px] font-medium flex items-center justify-center gap-1.5 transition"
            >
              <Wand2 className="w-3.5 h-3.5" /> Reencuadre Inteligente 9:16 (OpenCV)
            </button>
          )}
        </div>
      )}

      {/* Visual Effects */}
      {clip.clip_type !== 'audio' && !clip.text_overlay && (
        <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-2.5 space-y-2">
          <div className="flex items-center justify-between">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Efectos Visuales</p>
            {clip.effects.length > 0 && (
              <button
                onClick={() => onUpdateClip(clip.id, { effects: [] })}
                className="text-[10px] text-rose-400 hover:underline"
              >
                Limpiar
              </button>
            )}
          </div>
          <div className="flex flex-wrap gap-1">
            {EFFECTS.map((fx) => (
              <button
                key={fx}
                onClick={() => onAddEffect(clip.id, fx, 0.5)}
                className="px-2 py-0.5 rounded bg-slate-800 hover:bg-indigo-600 text-[10px] text-slate-200 transition"
              >
                + {fx}
              </button>
            ))}
          </div>
          {clip.effects.length > 0 && (
            <div className="flex flex-wrap gap-1 pt-1">
              {clip.effects.map((fx) => (
                <span key={fx.id} className="px-2 py-0.5 rounded-full bg-indigo-500/20 border border-indigo-500/40 text-indigo-200 text-[10px] flex items-center gap-1">
                  <Sparkles className="w-2.5 h-2.5" /> {fx.type}
                </span>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Clip Audio */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-2.5 space-y-2">
        <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Audio del Clip</p>
        <div className="flex items-center gap-2">
          <span className="w-16 text-slate-400 text-[11px]">Volumen</span>
          <input
            type="range"
            min={0}
            max={2.5}
            step={0.05}
            value={clip.audio.volume}
            onChange={(e) => onUpdateClip(clip.id, { audio: { volume: Number(e.target.value) } })}
            className="flex-1 accent-amber-400"
          />
          <span className="font-mono text-[10px] w-9 text-right">{Math.round(clip.audio.volume * 100)}%</span>
        </div>
        <div className="grid grid-cols-2 gap-1.5 text-[11px]">
          <label className="flex items-center gap-1.5 text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={clip.audio.denoise}
              onChange={(e) => onUpdateClip(clip.id, { audio: { denoise: e.target.checked } })}
              className="accent-sky-500"
            />
            Denoise
          </label>
          <label className="flex items-center gap-1.5 text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={clip.audio.normalize}
              onChange={(e) => onUpdateClip(clip.id, { audio: { normalize: e.target.checked } })}
              className="accent-sky-500"
            />
            Normalizar
          </label>
          <label className="flex items-center gap-1.5 text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={clip.audio.duck_under_speech}
              onChange={(e) => onUpdateClip(clip.id, { audio: { duck_under_speech: e.target.checked } })}
              className="accent-amber-500"
            />
            Ducking
          </label>
          <label className="flex items-center gap-1.5 text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={clip.audio.muted}
              onChange={(e) => onUpdateClip(clip.id, { audio: { muted: e.target.checked } })}
              className="accent-rose-500"
            />
            Silenciar
          </label>
        </div>
      </div>
    </div>
  )
}
