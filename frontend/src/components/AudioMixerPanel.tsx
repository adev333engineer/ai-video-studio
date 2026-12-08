import React, { useState } from 'react'
import { Headphones, Music2, Volume2, VolumeX, Waves } from 'lucide-react'
import type { MediaAsset, Project } from '../types/studio'

interface AudioMixerPanelProps {
  project: Project
  onUpdateTrack: (trackId: string, patch: Record<string, any>) => void
  onUpdateSettings: (patch: Record<string, any>) => void
  onAddBackgroundMusic: (assetId: string, volume: number, duck: boolean) => void
  onEnhanceAllAudio: () => void
}

export const AudioMixerPanel: React.FC<AudioMixerPanelProps> = ({
  project,
  onUpdateTrack,
  onUpdateSettings,
  onAddBackgroundMusic,
  onEnhanceAllAudio,
}) => {
  const audioAssets: MediaAsset[] = Object.values(project.assets).filter((a) => a.media_type === 'audio')
  const [selectedMusic, setSelectedMusic] = useState('')
  const [musicVol, setMusicVol] = useState(0.25)

  return (
    <div className="flex flex-col h-full gap-2.5 p-2.5 overflow-y-auto">
      {/* Master Bus Settings */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-2.5 space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
            <Waves className="w-4 h-4 text-sky-400" /> Master & Broadcast Audio
          </span>
          <span className="text-[10px] font-mono text-sky-300">
            {project.settings.master_target_lufs} LUFS
          </span>
        </div>

        <label className="flex items-center justify-between text-xs text-slate-300 cursor-pointer">
          <span>Normalización EBU R128</span>
          <input
            type="checkbox"
            checked={project.settings.master_normalize}
            onChange={(e) => onUpdateSettings({ master_normalize: e.target.checked })}
            className="accent-sky-500"
          />
        </label>

        <label className="flex items-center justify-between text-xs text-slate-300 cursor-pointer">
          <span>Auto-Ducking música bajo voz</span>
          <input
            type="checkbox"
            checked={project.settings.auto_duck_music}
            onChange={(e) => onUpdateSettings({ auto_duck_music: e.target.checked })}
            className="accent-sky-500"
          />
        </label>

        <button
          onClick={onEnhanceAllAudio}
          className="w-full py-1.5 rounded-md bg-sky-600/20 hover:bg-sky-600/35 border border-sky-500/40 text-sky-200 text-xs font-medium transition"
        >
          Aplicar Reducción de Ruido + Normalización
        </button>
      </div>

      {/* Add Background Music */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-2.5 space-y-2">
        <span className="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
          <Music2 className="w-3.5 h-3.5 text-amber-400" /> Música de Fondo (Pista A2)
        </span>
        {audioAssets.length === 0 ? (
          <p className="text-[11px] text-slate-500">Importa un archivo de audio (MP3/WAV) para añadir música de fondo.</p>
        ) : (
          <>
            <select
              value={selectedMusic || audioAssets[0].id}
              onChange={(e) => setSelectedMusic(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-xs text-slate-200"
            >
              {audioAssets.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name} ({a.duration.toFixed(1)}s)
                </option>
              ))}
            </select>
            <div className="flex items-center gap-2 text-[11px] text-slate-400">
              <span>Volumen</span>
              <input
                type="range"
                min={0.05}
                max={1.0}
                step={0.05}
                value={musicVol}
                onChange={(e) => setMusicVol(Number(e.target.value))}
                className="flex-1 accent-amber-400"
              />
              <span className="font-mono w-9 text-right">{Math.round(musicVol * 100)}%</span>
            </div>
            <button
              onClick={() => onAddBackgroundMusic(selectedMusic || audioAssets[0].id, musicVol, true)}
              className="w-full py-1.5 rounded-md bg-amber-500 hover:bg-amber-400 text-slate-950 text-xs font-semibold transition"
            >
              Añadir Música con Auto-Ducking
            </button>
          </>
        )}
      </div>

      {/* Track Mixer Strips */}
      <div className="space-y-1.5">
        <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 px-0.5">
          Mezclador por Pista
        </p>
        {project.tracks
          .filter((t) => t.track_type === 'video' || t.track_type === 'audio')
          .map((track) => (
            <div
              key={track.id}
              className="bg-slate-900/70 border border-slate-800 rounded-lg p-2 space-y-1.5"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-200 truncate">{track.name}</span>
                <div className="flex items-center gap-1">
                  <button
                    onClick={() => onUpdateTrack(track.id, { muted: !track.muted })}
                    title="Silenciar pista"
                    className={`p-1 rounded text-[10px] font-bold ${
                      track.muted ? 'bg-rose-600 text-white' : 'bg-slate-800 text-slate-400 hover:text-white'
                    }`}
                  >
                    {track.muted ? <VolumeX className="w-3 h-3" /> : <Volume2 className="w-3 h-3" />}
                  </button>
                  <button
                    onClick={() => onUpdateTrack(track.id, { solo: !track.solo })}
                    title="Solo pista"
                    className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                      track.solo ? 'bg-amber-500 text-slate-950' : 'bg-slate-800 text-slate-400 hover:text-white'
                    }`}
                  >
                    <Headphones className="w-3 h-3" />
                  </button>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <input
                  type="range"
                  min={0}
                  max={2.5}
                  step={0.05}
                  value={track.volume}
                  onChange={(e) => onUpdateTrack(track.id, { volume: Number(e.target.value) })}
                  className="flex-1 accent-indigo-500"
                />
                <span className="text-[11px] font-mono text-slate-300 w-10 text-right">
                  {Math.round(track.volume * 100)}%
                </span>
              </div>
            </div>
          ))}
      </div>
    </div>
  )
}
