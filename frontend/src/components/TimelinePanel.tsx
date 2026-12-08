import React, { useEffect, useMemo, useRef, useState } from 'react'
import {
  Captions,
  Copy,
  Eye,
  EyeOff,
  Film,
  Music,
  Plus,
  Scissors,
  Sparkles,
  Trash2,
  Type,
  Volume2,
  VolumeX,
  ZoomIn,
  ZoomOut,
} from 'lucide-react'
import type { Clip, Project } from '../types/studio'

interface TimelinePanelProps {
  project: Project
  playhead: number
  selectedClipId: string | null
  onSeek: (time: number) => void
  onSelectClip: (clipId: string | null) => void
  onMoveClip: (clipId: string, newStart: number) => void
  onSplitClip: (clipId: string) => void
  onDuplicateClip: (clipId: string) => void
  onDeleteClip: (clipId: string) => void
  onUpdateTrack: (trackId: string, patch: Record<string, any>) => void
  onAddTrack: (trackType: 'video' | 'audio' | 'overlay') => void
}

export const TimelinePanel: React.FC<TimelinePanelProps> = ({
  project,
  playhead,
  selectedClipId,
  onSeek,
  onSelectClip,
  onMoveClip,
  onSplitClip,
  onDuplicateClip,
  onDeleteClip,
  onUpdateTrack,
  onAddTrack,
}) => {
  const [pxPerSec, setPxPerSec] = useState(52)
  const [dragState, setDragState] = useState<{
    clipId: string
    startX: number
    origStart: number
    previewStart: number
    moved: boolean
  } | null>(null)
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!dragState) return
    const onWinMove = (e: MouseEvent) => {
      const dx = e.clientX - dragState.startX
      if (!dragState.moved && Math.abs(dx) < 4) return
      const next = Math.max(0, Number((dragState.origStart + dx / pxPerSec).toFixed(2)))
      setDragState((cur) => (cur ? { ...cur, previewStart: next, moved: true } : null))
    }
    const onWinUp = () => {
      setDragState((cur) => {
        if (cur && cur.moved && Math.abs(cur.previewStart - cur.origStart) > 0.03) {
          onMoveClip(cur.clipId, cur.previewStart)
        }
        return null
      })
    }
    window.addEventListener('mousemove', onWinMove)
    window.addEventListener('mouseup', onWinUp)
    return () => {
      window.removeEventListener('mousemove', onWinMove)
      window.removeEventListener('mouseup', onWinUp)
    }
  }, [dragState, pxPerSec, onMoveClip])

  const timelineSeconds = Math.max(20, Math.ceil(project.total_duration + 8))
  const timelineWidth = timelineSeconds * pxPerSec

  const ticks = useMemo(() => {
    const step = pxPerSec >= 60 ? 1 : pxPerSec >= 30 ? 2 : 5
    const arr: number[] = []
    for (let t = 0; t <= timelineSeconds; t += step) arr.push(t)
    return arr
  }, [timelineSeconds, pxPerSec])

  const handleRulerClick = (e: React.MouseEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect()
    const x = e.clientX - rect.left
    onSeek(Math.max(0, Number((x / pxPerSec).toFixed(3))))
  }

  const clipColor = (clip: Clip) => {
    if (clip.clip_type === 'motion_graphic') return 'bg-fuchsia-600/85 border-fuchsia-400/80'
    if (clip.clip_type === 'audio') return 'bg-amber-600/80 border-amber-400/70'
    if (clip.clip_type === 'text' || clip.clip_type === 'intro' || clip.clip_type === 'outro')
      return 'bg-emerald-600/80 border-emerald-400/70'
    if (clip.clip_type === 'image') return 'bg-cyan-600/80 border-cyan-400/70'
    return 'bg-indigo-600/85 border-indigo-400/70'
  }

  return (
    <section className="h-[34vh] min-h-[225px] max-h-[340px] shrink-0 bg-[#0b101d] border-t border-slate-800 flex flex-col select-none">
      {/* Timeline Header Bar */}
      <div className="h-9 shrink-0 px-3 bg-[#0e1526] border-b border-slate-800 flex items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <span className="text-xs font-semibold text-slate-200">Línea de Tiempo Multipista</span>
          <div className="h-3.5 w-px bg-slate-700 mx-1" />
          <button
            onClick={() => onAddTrack('video')}
            className="px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-[11px] text-slate-300 flex items-center gap-1"
          >
            <Plus className="w-3 h-3" /> Video
          </button>
          <button
            onClick={() => onAddTrack('audio')}
            className="px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-[11px] text-slate-300 flex items-center gap-1"
          >
            <Plus className="w-3 h-3" /> Audio
          </button>

          {selectedClipId && (
            <>
              <div className="h-3.5 w-px bg-slate-700 mx-1" />
              <button
                onClick={() => onSplitClip(selectedClipId)}
                className="px-2 py-0.5 rounded bg-sky-600/25 hover:bg-sky-600/40 border border-sky-500/40 text-[11px] text-sky-200 flex items-center gap-1"
              >
                <Scissors className="w-3 h-3" /> Dividir
              </button>
              <button
                onClick={() => onDuplicateClip(selectedClipId)}
                className="px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-[11px] text-slate-200 flex items-center gap-1"
              >
                <Copy className="w-3 h-3" /> Duplicar
              </button>
              <button
                onClick={() => onDeleteClip(selectedClipId)}
                className="px-2 py-0.5 rounded bg-rose-600/25 hover:bg-rose-600/45 border border-rose-500/40 text-[11px] text-rose-200 flex items-center gap-1"
              >
                <Trash2 className="w-3 h-3" /> Eliminar
              </button>
            </>
          )}
        </div>

        <div className="flex items-center gap-2">
          <ZoomOut className="w-3.5 h-3.5 text-slate-400" />
          <input
            type="range"
            min={16}
            max={140}
            value={pxPerSec}
            onChange={(e) => setPxPerSec(Number(e.target.value))}
            className="w-24 accent-indigo-500"
          />
          <ZoomIn className="w-3.5 h-3.5 text-slate-400" />
        </div>
      </div>

      {/* Main Scrollable Timeline Body */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Track Headers */}
        <div className="w-44 shrink-0 bg-[#0d1322] border-r border-slate-800 flex flex-col overflow-hidden">
          <div className="h-7 border-b border-slate-800 px-2.5 flex items-center text-[10px] font-mono text-slate-500">
            PISTAS ({project.tracks.length})
          </div>
          <div className="flex-1 overflow-y-auto">
            {project.tracks.map((tr) => (
              <div
                key={tr.id}
                className="h-12 border-b border-slate-800/80 px-2 flex items-center justify-between gap-1"
              >
                <div className="flex items-center gap-1.5 min-w-0">
                  {tr.track_type === 'video' ? (
                    <Film className="w-3.5 h-3.5 text-indigo-400 shrink-0" />
                  ) : tr.track_type === 'overlay' ? (
                    <Type className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                  ) : (
                    <Music className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                  )}
                  <span className="text-[11px] font-medium text-slate-200 truncate" title={tr.name}>
                    {tr.name}
                  </span>
                </div>
                <div className="flex items-center gap-0.5">
                  <button
                    onClick={() => onUpdateTrack(tr.id, { visible: !tr.visible })}
                    className={`p-1 rounded ${tr.visible ? 'text-slate-400 hover:text-white' : 'text-rose-400'}`}
                    title="Mostrar/Ocultar"
                  >
                    {tr.visible ? <Eye className="w-3 h-3" /> : <EyeOff className="w-3 h-3" />}
                  </button>
                  <button
                    onClick={() => onUpdateTrack(tr.id, { muted: !tr.muted })}
                    className={`p-1 rounded ${tr.muted ? 'text-rose-400' : 'text-slate-400 hover:text-white'}`}
                    title="Silenciar"
                  >
                    {tr.muted ? <VolumeX className="w-3 h-3" /> : <Volume2 className="w-3 h-3" />}
                  </button>
                </div>
              </div>
            ))}
            {/* Subtitle Track Header */}
            <div className="h-9 border-b border-slate-800/80 px-2 flex items-center gap-1.5 bg-slate-900/40">
              <Captions className="w-3.5 h-3.5 text-amber-300 shrink-0" />
              <span className="text-[11px] font-medium text-amber-200">Subtítulos ({project.subtitles.length})</span>
            </div>
          </div>
        </div>

        {/* Right Scrollable Lanes */}
        <div ref={scrollRef} className="flex-1 overflow-auto relative bg-[#090d17]">
          <div style={{ width: timelineWidth, minHeight: '100%' }} className="relative">
            {/* Time Ruler + AI Markers */}
            <div
              onClick={handleRulerClick}
              className="h-7 sticky top-0 z-20 bg-[#0f172a] border-b border-slate-800 cursor-pointer relative"
            >
              {ticks.map((t) => (
                <div
                  key={t}
                  style={{ left: t * pxPerSec }}
                  className="absolute top-0 bottom-0 border-l border-slate-700/70 pl-1 text-[10px] font-mono text-slate-400 pt-1"
                >
                  {t}s
                </div>
              ))}
              {project.markers.map((mk) => (
                <div
                  key={mk.id}
                  onClick={(e) => {
                    e.stopPropagation()
                    onSeek(mk.time)
                  }}
                  style={{ left: mk.time * pxPerSec, backgroundColor: mk.color }}
                  title={`${mk.label} (${mk.time.toFixed(1)}s)`}
                  className="absolute bottom-0.5 w-2.5 h-2.5 -ml-1 rounded-full border border-black shadow cursor-pointer"
                />
              ))}
            </div>

            {/* Playhead Needle */}
            <div
              style={{ left: playhead * pxPerSec }}
              className="absolute top-0 bottom-0 w-0.5 bg-rose-500 z-30 pointer-events-none"
            >
              <div className="w-3 h-3 bg-rose-500 -ml-[5px] rounded-b-sm shadow" />
            </div>

            {/* Track Lanes */}
            {project.tracks.map((tr) => (
              <div
                key={tr.id}
                onClick={() => onSelectClip(null)}
                className="h-12 border-b border-slate-800/70 relative bg-slate-950/35"
              >
                {tr.clips.map((clip) => {
                  const isDragging = dragState?.clipId === clip.id && dragState.moved
                  const leftSec = isDragging ? dragState.previewStart : clip.timeline_start
                  const leftPx = leftSec * pxPerSec
                  const widthPx = Math.max(22, clip.duration * pxPerSec)
                  const selected = selectedClipId === clip.id
                  const asset = clip.asset_id ? project.assets[clip.asset_id] : null
                  const peaks = asset?.waveform_peaks?.slice(0, 48) || []

                  return (
                    <div
                      key={clip.id}
                      onClick={(e) => {
                        e.stopPropagation()
                        onSelectClip(clip.id)
                      }}
                      onMouseDown={(e) => {
                        e.stopPropagation()
                        onSelectClip(clip.id)
                        setDragState({
                          clipId: clip.id,
                          startX: e.clientX,
                          origStart: clip.timeline_start,
                          previewStart: clip.timeline_start,
                          moved: false,
                        })
                      }}
                      style={{ left: leftPx, width: widthPx }}
                      className={`absolute top-1 bottom-1 rounded-md border px-1.5 py-0.5 overflow-hidden cursor-grab active:cursor-grabbing transition-shadow ${clipColor(
                        clip,
                      )} ${selected ? 'ring-2 ring-white shadow-lg z-10' : 'opacity-90 hover:opacity-100'}`}
                    >
                      {/* Waveform background */}
                      {peaks.length > 0 && (
                        <div className="absolute inset-x-0 bottom-0 h-5 flex items-end gap-px opacity-30 pointer-events-none px-0.5">
                          {peaks.map((pk, idx) => (
                            <div
                              key={idx}
                              style={{ height: `${Math.max(12, Math.round(pk * 100))}%` }}
                              className="flex-1 bg-white rounded-t-[1px]"
                            />
                          ))}
                        </div>
                      )}

                      <div className="relative z-10 flex items-center justify-between gap-1 text-[10px] font-semibold text-white">
                        <span className="truncate">{clip.name}</span>
                        <span className="font-mono text-[9px] text-white/80 shrink-0">{clip.duration.toFixed(1)}s</span>
                      </div>
                      <div className="relative z-10 flex items-center gap-1 mt-0.5 text-[9px] text-white/80">
                        {clip.speed !== 1 && <span className="bg-black/40 px-1 rounded">{clip.speed}x</span>}
                        {clip.transition_in.type !== 'none' && (
                          <span className="bg-sky-950/70 px-1 rounded">{clip.transition_in.type}</span>
                        )}
                        {clip.color_grade.preset !== 'none' && (
                          <span className="bg-violet-950/70 px-1 rounded">{clip.color_grade.preset}</span>
                        )}
                        {clip.effects.length > 0 && (
                          <span className="bg-black/40 px-1 rounded flex items-center gap-0.5">
                            <Sparkles className="w-2.5 h-2.5" /> {clip.effects.length}
                          </span>
                        )}
                      </div>
                    </div>
                  )
                })}
              </div>
            ))}

            {/* Subtitle Lane */}
            <div className="h-9 border-b border-slate-800/70 relative bg-amber-950/10">
              {project.subtitles.map((cue) => (
                <div
                  key={cue.id}
                  onClick={() => onSeek(cue.start)}
                  style={{
                    left: cue.start * pxPerSec,
                    width: Math.max(18, (cue.end - cue.start) * pxPerSec),
                  }}
                  title={cue.text}
                  className="absolute top-1 bottom-1 rounded bg-amber-500/30 border border-amber-400/60 px-1.5 flex items-center text-[10px] text-amber-100 truncate cursor-pointer hover:bg-amber-500/45"
                >
                  {cue.text}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
