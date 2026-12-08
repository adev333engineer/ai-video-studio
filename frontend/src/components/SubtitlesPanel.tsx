import React, { useState } from 'react'
import { Captions, Download, Plus, Sparkles, Trash2 } from 'lucide-react'
import type { SubtitleCue, SubtitleStyle } from '../types/studio'

interface SubtitlesPanelProps {
  cues: SubtitleCue[]
  style: SubtitleStyle
  playhead: number
  busyAction: string | null
  onAutoTranscribe: (preset: string, language: string | null) => void
  onUpdateStyle: (patch: Record<string, any>) => void
  onUpdateCue: (cueId: string, patch: Record<string, any>) => void
  onDeleteCue: (cueId: string) => void
  onAddCue: (start: number, end: number, text: string) => void
  onExportSubtitles: (fmt: 'srt' | 'vtt' | 'ass') => void
  onSeek: (time: number) => void
}

const PRESETS = [
  { id: 'hormozi_pop', label: 'Hormozi Pop (Rebote + Énfasis)' },
  { id: 'gaming_neon', label: 'Gaming Neon (Esports)' },
  { id: 'mrbeast_impact', label: 'MrBeast Impact' },
  { id: 'iman_clean', label: 'Iman Clean (Minimal)' },
  { id: 'tiktok_bold', label: 'TikTok Bold (Palabra)' },
  { id: 'karaoke_highlight', label: 'Karaoke Highlight' },
  { id: 'youtube_clean', label: 'YouTube Limpio' },
  { id: 'instagram_modern', label: 'Instagram Moderno' },
  { id: 'cinematic_minimal', label: 'Cinemático Minimal' },
]

export const SubtitlesPanel: React.FC<SubtitlesPanelProps> = ({
  cues,
  style,
  playhead,
  busyAction,
  onAutoTranscribe,
  onUpdateStyle,
  onUpdateCue,
  onDeleteCue,
  onAddCue,
  onExportSubtitles,
  onSeek,
}) => {
  const [lang, setLang] = useState('')
  const [newText, setNewText] = useState('')

  return (
    <div className="flex flex-col h-full gap-2.5 p-2.5 overflow-hidden">
      {/* Whisper Auto Transcribe */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-2.5 space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
            <Captions className="w-4 h-4 text-amber-400" /> Subtítulos IA (Whisper)
          </span>
          <label className="flex items-center gap-1 text-[11px] text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={style.burn_in}
              onChange={(e) => onUpdateStyle({ burn_in: e.target.checked })}
              className="accent-indigo-500"
            />
            Quemar en vídeo
          </label>
        </div>

        <div className="grid grid-cols-2 gap-1.5">
          <select
            value={style.preset}
            onChange={(e) => onUpdateStyle({ preset: e.target.value })}
            className="bg-slate-950 border border-slate-700 rounded-md px-2 py-1 text-[11px] text-slate-200"
          >
            {PRESETS.map((p) => (
              <option key={p.id} value={p.id}>
                {p.label}
              </option>
            ))}
          </select>
          <input
            value={lang}
            onChange={(e) => setLang(e.target.value)}
            placeholder="Idioma (auto / es / en)"
            className="bg-slate-950 border border-slate-700 rounded-md px-2 py-1 text-[11px] text-slate-200 placeholder:text-slate-500"
          />
        </div>

        <div className="flex items-center justify-between gap-2 text-[10px] text-slate-300">
          <label className="flex items-center gap-1 cursor-pointer">
            <input
              type="checkbox"
              checked={style.bounce_animation ?? false}
              onChange={(e) => onUpdateStyle({ bounce_animation: e.target.checked })}
              className="accent-amber-400"
            />
            Rebote Pop
          </label>
          <label className="flex items-center gap-1 cursor-pointer">
            <input
              type="checkbox"
              checked={style.keyword_emphasis ?? true}
              onChange={(e) => onUpdateStyle({ keyword_emphasis: e.target.checked })}
              className="accent-emerald-400"
            />
            Énfasis Clave
          </label>
        </div>

        <button
          onClick={() => onAutoTranscribe(style.preset, lang.trim() || null)}
          disabled={!!busyAction}
          className="w-full py-1.5 rounded-md bg-gradient-to-r from-amber-500 to-orange-500 hover:from-amber-400 hover:to-orange-400 text-slate-950 font-semibold text-xs flex items-center justify-center gap-1.5 disabled:opacity-40 transition"
        >
          <Sparkles className="w-3.5 h-3.5" />
          Auto-Transcribir y Sincronizar
        </button>

        <div className="flex items-center gap-1">
          {(['srt', 'vtt', 'ass'] as const).map((fmt) => (
            <button
              key={fmt}
              onClick={() => onExportSubtitles(fmt)}
              disabled={cues.length === 0}
              className="flex-1 py-1 rounded bg-slate-800 hover:bg-slate-700 text-[10px] font-semibold uppercase text-slate-300 flex items-center justify-center gap-1 disabled:opacity-35"
            >
              <Download className="w-3 h-3" /> .{fmt}
            </button>
          ))}
        </div>
      </div>

      {/* Add Manual Cue */}
      <div className="flex gap-1">
        <input
          value={newText}
          onChange={(e) => setNewText(e.target.value)}
          placeholder={`Añadir subtítulo en ${playhead.toFixed(1)}s...`}
          className="flex-1 bg-slate-900 border border-slate-700 rounded-md px-2 py-1 text-xs text-slate-200 placeholder:text-slate-500"
        />
        <button
          onClick={() => {
            if (!newText.trim()) return
            onAddCue(Number(playhead.toFixed(2)), Number((playhead + 2.5).toFixed(2)), newText.trim())
            setNewText('')
          }}
          className="px-2.5 py-1 rounded-md bg-indigo-600 hover:bg-indigo-500 text-white text-xs"
        >
          <Plus className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Cue List */}
      <div className="flex-1 overflow-y-auto space-y-1.5 pr-0.5">
        {cues.length === 0 && (
          <div className="text-center text-xs text-slate-500 py-8">
            No hay subtítulos aún. Ejecuta Auto-Transcribir o añade uno manual.
          </div>
        )}
        {cues.map((cue) => {
          const active = playhead >= cue.start && playhead <= cue.end
          return (
            <div
              key={cue.id}
              className={`rounded-lg border p-2 transition ${
                active
                  ? 'bg-amber-500/15 border-amber-400/60'
                  : 'bg-slate-900/70 border-slate-800 hover:border-slate-700'
              }`}
            >
              <div className="flex items-center justify-between text-[10px] font-mono text-slate-400 mb-1">
                <button onClick={() => onSeek(cue.start)} className="hover:text-amber-300">
                  {cue.start.toFixed(2)}s → {cue.end.toFixed(2)}s
                </button>
                <button onClick={() => onDeleteCue(cue.id)} className="text-slate-500 hover:text-rose-400">
                  <Trash2 className="w-3 h-3" />
                </button>
              </div>
              <textarea
                rows={2}
                defaultValue={cue.text}
                onBlur={(e) => {
                  const val = e.target.value.trim()
                  if (val && val !== cue.text) onUpdateCue(cue.id, { text: val })
                }}
                className="w-full bg-slate-950/70 border border-slate-800 rounded px-1.5 py-1 text-xs text-slate-100 resize-none focus:outline-none focus:border-amber-400"
              />
            </div>
          )
        })}
      </div>
    </div>
  )
}
