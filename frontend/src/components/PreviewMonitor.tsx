import React, { useEffect, useMemo, useRef, useState } from 'react'
import {
  ChevronLeft,
  ChevronRight,
  Pause,
  Play,
  SkipBack,
  SkipForward,
  Smartphone,
} from 'lucide-react'
import type { Clip, Project } from '../types/studio'

interface PreviewMonitorProps {
  project: Project
  playhead: number
  isPlaying: boolean
  onTogglePlay: () => void
  onSeek: (time: number) => void
}

function formatTC(sec: number): string {
  const s = Math.max(0, sec)
  const m = Math.floor(s / 60)
  const r = s - m * 60
  return `${String(m).padStart(2, '0')}:${r.toFixed(2).padStart(5, '0')}`
}

function buildCssFilter(clip: Clip | null): string {
  if (!clip) return 'none'
  const cg = clip.color_grade
  let b = 1 + cg.brightness
  let c = cg.contrast
  let s = cg.saturation
  let hue = cg.hue

  if (cg.preset === 'cinematic') {
    c *= 1.12
    s *= 0.92
  } else if (cg.preset === 'vibrant') {
    c *= 1.1
    s *= 1.32
  } else if (cg.preset === 'gaming_hdr') {
    c *= 1.16
    s *= 1.28
  } else if (cg.preset === 'bw') {
    s = 0
    c *= 1.18
  } else if (cg.preset === 'vintage') {
    s *= 0.72
    c *= 0.94
  } else if (cg.preset === 'warm') {
    hue -= 8
    s *= 1.08
  } else if (cg.preset === 'cool') {
    hue += 12
  } else if (cg.preset === 'cinematic_teal_orange') {
    c *= 1.18
    s *= 1.14
    hue -= 6
  } else if (cg.preset === 'noir_contrast') {
    s = 0.08
    c *= 1.38
    b *= 0.94
  } else if (cg.preset === 'golden_hour') {
    hue -= 14
    s *= 1.2
    b *= 1.04
  } else if (cg.preset === 'cyberpunk_neon') {
    c *= 1.24
    s *= 1.48
    hue += 14
  } else if (cg.preset === 'vintage_35mm') {
    s *= 0.78
    c *= 1.06
    hue -= 5
  }

  const parts = [`brightness(${b.toFixed(2)})`, `contrast(${c.toFixed(2)})`, `saturate(${s.toFixed(2)})`]
  if (Math.abs(hue) > 0.5) parts.push(`hue-rotate(${hue.toFixed(1)}deg)`)
  for (const fx of clip.effects) {
    if (fx.type === 'blur') parts.push(`blur(${(fx.intensity * 8).toFixed(1)}px)`)
    if (fx.type === 'grayscale') parts.push('grayscale(1)')
    if (fx.type === 'sepia') parts.push(`sepia(${fx.intensity.toFixed(2)})`)
    if (fx.type === 'negate') parts.push('invert(1)')
  }
  return parts.join(' ')
}

export const PreviewMonitor: React.FC<PreviewMonitorProps> = ({
  project,
  playhead,
  isPlaying,
  onTogglePlay,
  onSeek,
}) => {
  const videoRef = useRef<HTMLVideoElement>(null)
  const [showSafeZones, setShowSafeZones] = useState(false)

  // Find top-most active video/image/intro clip and active text overlays at current playhead
  const activeVisual = useMemo(() => {
    const vTracks = project.tracks.filter((t) => t.visible && t.track_type === 'video')
    for (const tr of vTracks) {
      for (const c of tr.clips) {
        if (c.enabled && playhead >= c.timeline_start && playhead <= c.timeline_end + 0.02) {
          return c
        }
      }
    }
    return null
  }, [project.tracks, playhead])

  const activeOverlays = useMemo(() => {
    const out: Clip[] = []
    for (const tr of project.tracks) {
      if (!tr.visible || tr.track_type !== 'overlay') continue
      for (const c of tr.clips) {
        if (c.enabled && c.text_overlay && playhead >= c.timeline_start && playhead <= c.timeline_end) {
          out.push(c)
        }
      }
    }
    return out
  }, [project.tracks, playhead])

  const activeMotionOverlays = useMemo(() => {
    const out: Clip[] = []
    for (const tr of project.tracks) {
      if (!tr.visible || tr.track_type !== 'overlay') continue
      for (const c of tr.clips) {
        if (
          c.enabled &&
          c.clip_type === 'motion_graphic' &&
          c.motion_graphic &&
          playhead >= c.timeline_start &&
          playhead <= c.timeline_end + 0.02
        ) {
          out.push(c)
        }
      }
    }
    return out
  }, [project.tracks, playhead])

  const activeSubtitle = useMemo(() => {
    return project.subtitles.find((c) => playhead >= c.start && playhead <= c.end) || null
  }, [project.subtitles, playhead])

  const activeAsset = activeVisual?.asset_id ? project.assets[activeVisual.asset_id] : null
  const streamUrl = activeAsset && activeAsset.media_type === 'video' ? `/api/media/${activeAsset.id}/stream` : null

  // Sync HTML5 video element to playhead
  useEffect(() => {
    const vid = videoRef.current
    if (!vid || !activeVisual || !streamUrl) return
    const targetSrcTime = activeVisual.source_start + (playhead - activeVisual.timeline_start) * activeVisual.speed
    vid.playbackRate = Math.max(0.25, Math.min(4.0, activeVisual.speed))
    vid.muted = activeVisual.audio.muted
    vid.volume = Math.max(0, Math.min(1, activeVisual.audio.volume))

    if (Math.abs(vid.currentTime - targetSrcTime) > (isPlaying ? 0.35 : 0.06)) {
      vid.currentTime = Math.max(0, targetSrcTime)
    }
    if (isPlaying && vid.paused) {
      vid.play().catch(() => {})
    } else if (!isPlaying && !vid.paused) {
      vid.pause()
    }
  }, [playhead, isPlaying, activeVisual, streamUrl])

  const aspectRatio = project.settings.width / Math.max(1, project.settings.height)
  const isVertical = aspectRatio < 0.8

  return (
    <div className="flex flex-col h-full bg-[#070a12] overflow-hidden">
      {/* Canvas Stage */}
      <div className="flex-1 flex items-center justify-center p-3 overflow-hidden relative">
        <div
          className="relative bg-black rounded-lg overflow-hidden shadow-2xl border border-slate-800/90 flex items-center justify-center"
          style={{
            aspectRatio: `${project.settings.width} / ${project.settings.height}`,
            maxHeight: '100%',
            maxWidth: '100%',
            height: isVertical ? '100%' : undefined,
            width: isVertical ? undefined : '100%',
          }}
        >
          {/* Active Video / Image / Intro Card / Motion Graphic */}
          {activeVisual?.clip_type === 'motion_graphic' && activeVisual.motion_graphic ? (
            <img
              src={`/api/motion/preview/${activeVisual.id}`}
              alt={activeVisual.name}
              className="w-full h-full object-contain"
            />
          ) : activeVisual?.text_overlay && (activeVisual.clip_type === 'intro' || activeVisual.clip_type === 'outro') ? (
            <div
              className="w-full h-full flex flex-col items-center justify-center p-6 text-center"
              style={{ backgroundColor: activeVisual.text_overlay.bg_color }}
            >
              <div
                className="w-16 h-1.5 rounded-full mb-4"
                style={{ backgroundColor: activeVisual.text_overlay.accent_color }}
              />
              <h2
                className="font-bold tracking-tight drop-shadow"
                style={{
                  color: activeVisual.text_overlay.color,
                  fontSize: isVertical ? '1.35rem' : '1.9rem',
                }}
              >
                {activeVisual.text_overlay.text}
              </h2>
              {activeVisual.text_overlay.subtitle_text && (
                <p className="text-slate-300 text-xs sm:text-sm mt-2">{activeVisual.text_overlay.subtitle_text}</p>
              )}
            </div>
          ) : streamUrl ? (
            <video
              ref={videoRef}
              key={activeAsset?.id}
              src={streamUrl}
              playsInline
              className="w-full h-full object-contain transition-transform duration-75"
              style={{
                filter: buildCssFilter(activeVisual),
                opacity: activeVisual?.transform.opacity ?? 1,
                transform: activeVisual
                  ? `scale(${activeVisual.transform.scale}) rotate(${activeVisual.transform.rotation}deg) scaleX(${
                      activeVisual.transform.flip_h ? -1 : 1
                    }) scaleY(${activeVisual.transform.flip_v ? -1 : 1})`
                  : undefined,
                objectFit:
                  project.settings.reframe_mode === 'fill' || project.settings.reframe_mode === 'smart_reframe'
                    ? 'cover'
                    : 'contain',
              }}
            />
          ) : activeAsset && activeAsset.media_type === 'image' ? (
            <img
              src={`/api/media/${activeAsset.id}/stream`}
              alt={activeAsset.name}
              className="w-full h-full object-contain"
              style={{ filter: buildCssFilter(activeVisual) }}
            />
          ) : (
            <div className="text-center px-6 text-slate-600 select-none">
              <p className="text-sm font-medium text-slate-400">Vista Previa del Estudio</p>
              <p className="text-xs mt-1">
                Importa un vídeo o pide a Antigravity en la Consola IA que monte tu proyecto
              </p>
            </div>
          )}

          {/* Text / Lower-Third Overlays */}
          {activeOverlays.map((ov) => {
            const spec = ov.text_overlay!
            const posClass =
              spec.position === 'top'
                ? 'top-5 left-1/2 -translate-x-1/2'
                : spec.position === 'bottom'
                  ? 'bottom-12 left-1/2 -translate-x-1/2'
                  : spec.position === 'bottom_left'
                    ? 'bottom-10 left-5'
                    : spec.position === 'top_left'
                      ? 'top-5 left-5'
                      : 'top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2'
            return (
              <div
                key={ov.id}
                className={`absolute ${posClass} px-3.5 py-2 rounded-lg shadow-lg pointer-events-none max-w-[85%]`}
                style={{
                  backgroundColor: `${spec.bg_color}${Math.round(spec.bg_opacity * 255)
                    .toString(16)
                    .padStart(2, '0')}`,
                  borderLeft: spec.style === 'lower_third' ? `4px solid ${spec.accent_color}` : undefined,
                }}
              >
                <p className="font-bold text-sm leading-tight" style={{ color: spec.color }}>
                  {spec.text}
                </p>
                {spec.subtitle_text && <p className="text-[11px] text-slate-200 mt-0.5">{spec.subtitle_text}</p>}
              </div>
            )
          })}

          {/* Programmatic RGBA Motion Graphic Overlays */}
          {activeMotionOverlays.map((mg) => (
            <img
              key={mg.id}
              src={`/api/motion/preview/${mg.id}`}
              alt={mg.name}
              className="absolute inset-0 w-full h-full object-contain pointer-events-none"
            />
          ))}

          {/* Cinematic 2.39:1 Letterbox Preview Bars */}
          {activeVisual?.effects?.some((fx) => fx.type === 'cinematic_bars') && (
            <>
              <div className="absolute top-0 inset-x-0 h-[12%] bg-black pointer-events-none" />
              <div className="absolute bottom-0 inset-x-0 h-[12%] bg-black pointer-events-none" />
            </>
          )}

          {/* Live Synchronized Subtitle Overlay */}
          {activeSubtitle && (
            <div className="absolute bottom-6 left-1/2 -translate-x-1/2 max-w-[90%] px-3 py-1 rounded-md bg-black/65 backdrop-blur-[2px] text-center pointer-events-none">
              <p
                className={`font-extrabold tracking-tight drop-shadow-[0_2px_2px_rgba(0,0,0,0.95)] ${
                  project.subtitle_style.uppercase ? 'uppercase' : ''
                }`}
                style={{
                  color: project.subtitle_style.primary_color,
                  fontSize: isVertical ? '0.95rem' : '1.05rem',
                }}
              >
                {activeSubtitle.words.length > 0
                  ? activeSubtitle.words.map((w, idx) => {
                      const active = playhead >= w.start && playhead <= w.end
                      return (
                        <span
                          key={idx}
                          style={{
                            color: active
                              ? project.subtitle_style.highlight_color
                              : project.subtitle_style.primary_color,
                          }}
                        >
                          {w.word}{' '}
                        </span>
                      )
                    })
                  : activeSubtitle.text}
              </p>
            </div>
          )}

          {/* Mobile TikTok / Reels Safe Zone Guide */}
          {showSafeZones && (
            <div className="absolute inset-0 pointer-events-none border-2 border-pink-500/40">
              <div className="absolute top-0 inset-x-0 h-[12%] bg-pink-500/10 border-b border-dashed border-pink-400/50 text-[9px] text-pink-300 flex items-center justify-center">
                Zona segura superior
              </div>
              <div className="absolute bottom-0 inset-x-0 h-[22%] bg-pink-500/10 border-t border-dashed border-pink-400/50 text-[9px] text-pink-300 flex items-center justify-center">
                UI TikTok / Reels (descripción y botones)
              </div>
              <div className="absolute right-0 top-[25%] bottom-[22%] w-[16%] bg-pink-500/10 border-l border-dashed border-pink-400/50" />
            </div>
          )}
        </div>
      </div>

      {/* Transport Bar */}
      <div className="h-11 shrink-0 bg-[#0d1322] border-t border-slate-800/90 px-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-xs font-mono">
          <span className="text-indigo-300 font-semibold">{formatTC(playhead)}</span>
          <span className="text-slate-600">/</span>
          <span className="text-slate-400">{formatTC(project.total_duration)}</span>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            onClick={() => onSeek(0)}
            title="Inicio"
            className="p-1.5 rounded-md hover:bg-slate-800 text-slate-300 hover:text-white transition"
          >
            <SkipBack className="w-4 h-4" />
          </button>
          <button
            onClick={() => onSeek(Math.max(0, playhead - 0.5))}
            title="-0.5s"
            className="p-1.5 rounded-md hover:bg-slate-800 text-slate-300 hover:text-white transition"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          <button
            onClick={onTogglePlay}
            title="Reproducir / Pausar (Espacio)"
            className="w-8 h-8 rounded-full bg-indigo-600 hover:bg-indigo-500 text-white flex items-center justify-center shadow transition"
          >
            {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4 ml-0.5" />}
          </button>
          <button
            onClick={() => onSeek(Math.min(project.total_duration, playhead + 0.5))}
            title="+0.5s"
            className="p-1.5 rounded-md hover:bg-slate-800 text-slate-300 hover:text-white transition"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
          <button
            onClick={() => onSeek(project.total_duration)}
            title="Final"
            className="p-1.5 rounded-md hover:bg-slate-800 text-slate-300 hover:text-white transition"
          >
            <SkipForward className="w-4 h-4" />
          </button>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowSafeZones((v) => !v)}
            title="Mostrar guías seguras de móvil (TikTok / Reels)"
            className={`flex items-center gap-1 px-2 py-1 rounded text-[11px] border transition ${
              showSafeZones
                ? 'bg-pink-500/20 border-pink-500/50 text-pink-200'
                : 'bg-slate-900 border-slate-700 text-slate-400 hover:text-slate-200'
            }`}
          >
            <Smartphone className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Guías UI</span>
          </button>
        </div>
      </div>
    </div>
  )
}
