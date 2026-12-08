import React, { useState } from 'react'
import { CheckCircle2, Download, ExternalLink, Layers, Plus, ShieldCheck } from 'lucide-react'
import type { ExportJob, ExportProfile } from '../types/studio'

interface ExportPanelProps {
  profiles: ExportProfile[]
  jobs: ExportJob[]
  totalDuration: number
  onExportSingle: (payload: Record<string, any>) => void
  onExportBatch: (profileIds: string[]) => void
  onSaveCustomProfile: (profile: Partial<ExportProfile>) => void
}

export const ExportPanel: React.FC<ExportPanelProps> = ({
  profiles,
  jobs,
  totalDuration,
  onExportSingle,
  onExportBatch,
  onSaveCustomProfile,
}) => {
  const [selectedProfileId, setSelectedProfileId] = useState('youtube_1080p')
  const [batchIds, setBatchIds] = useState<string[]>(['youtube_1080p', 'tiktok_vertical', 'instagram_reels'])
  const [useRange, setUseRange] = useState(false)
  const [rangeStart, setRangeStart] = useState(0)
  const [rangeEnd, setRangeEnd] = useState(Math.max(1, Number(totalDuration.toFixed(1))))
  const [burnSubs, setBurnSubs] = useState(true)
  const [useHw, setUseHw] = useState(true)
  const [showCustomForm, setShowCustomForm] = useState(false)
  const [customName, setCustomName] = useState('Mi Plataforma Custom')
  const [customW, setCustomW] = useState(1080)
  const [customH, setCustomH] = useState(1350)
  const [customFps, setCustomFps] = useState(30)

  const selectedProfile = profiles.find((p) => p.id === selectedProfileId) || profiles[0]

  const toggleBatch = (id: string) => {
    setBatchIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]))
  }

  return (
    <div className="flex flex-col h-full p-2.5 gap-2.5 overflow-y-auto text-xs">
      {/* Profile Selector */}
      <div className="bg-slate-900 border border-slate-800 rounded-lg p-2.5 space-y-2">
        <div className="flex items-center justify-between">
          <span className="font-semibold text-slate-100 flex items-center gap-1.5">
            <Download className="w-4 h-4 text-indigo-400" /> Perfil de Plataforma
          </span>
          <button
            onClick={() => setShowCustomForm((v) => !v)}
            className="text-[10px] text-indigo-300 hover:text-indigo-200 flex items-center gap-0.5"
          >
            <Plus className="w-3 h-3" /> Nuevo perfil
          </button>
        </div>

        <select
          value={selectedProfileId}
          onChange={(e) => setSelectedProfileId(e.target.value)}
          className="w-full bg-slate-950 border border-slate-700 rounded-md px-2 py-1.5 text-xs text-slate-100"
        >
          {profiles.map((p) => (
            <option key={p.id} value={p.id}>
              [{p.platform.toUpperCase()}] {p.name} ({p.width}×{p.height})
            </option>
          ))}
        </select>

        {selectedProfile && (
          <div className="text-[10px] text-slate-400 bg-slate-950/70 rounded p-2 space-y-0.5">
            <p className="text-slate-300">{selectedProfile.description}</p>
            <p className="font-mono">
              {selectedProfile.width}×{selectedProfile.height} · {selectedProfile.fps}fps · {selectedProfile.video_codec.toUpperCase()} · Reframe: {selectedProfile.reframe_mode}
            </p>
          </div>
        )}

        <div className="grid grid-cols-2 gap-1.5 text-[11px]">
          <label className="flex items-center gap-1.5 text-slate-300 cursor-pointer">
            <input type="checkbox" checked={burnSubs} onChange={(e) => setBurnSubs(e.target.checked)} className="accent-indigo-500" />
            Subtítulos quemados
          </label>
          <label className="flex items-center gap-1.5 text-slate-300 cursor-pointer">
            <input type="checkbox" checked={useHw} onChange={(e) => setUseHw(e.target.checked)} className="accent-emerald-500" />
            GPU NVENC
          </label>
        </div>

        <label className="flex items-center gap-1.5 text-[11px] text-slate-300 cursor-pointer">
          <input type="checkbox" checked={useRange} onChange={(e) => setUseRange(e.target.checked)} className="accent-indigo-500" />
          Exportar solo fragmento seleccionado
        </label>

        {useRange && (
          <div className="grid grid-cols-2 gap-1.5">
            <input
              type="number"
              min={0}
              step={0.5}
              value={rangeStart}
              onChange={(e) => setRangeStart(Number(e.target.value))}
              className="bg-slate-950 border border-slate-700 rounded px-2 py-1 text-slate-100"
              placeholder="Inicio (s)"
            />
            <input
              type="number"
              min={0.5}
              step={0.5}
              value={rangeEnd}
              onChange={(e) => setRangeEnd(Number(e.target.value))}
              className="bg-slate-950 border border-slate-700 rounded px-2 py-1 text-slate-100"
              placeholder="Fin (s)"
            />
          </div>
        )}

        <button
          onClick={() =>
            onExportSingle({
              profile_id: selectedProfileId,
              burn_subtitles: burnSubs,
              use_hw_accel: useHw,
              start_time: useRange ? rangeStart : null,
              end_time: useRange ? rangeEnd : null,
            })
          }
          className="w-full py-2 rounded-md bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white font-semibold shadow transition"
        >
          Renderizar y Verificar MP4
        </button>
      </div>

      {/* Custom Profile Builder */}
      {showCustomForm && (
        <div className="bg-slate-900 border border-indigo-500/40 rounded-lg p-2.5 space-y-2">
          <p className="font-semibold text-indigo-300">Crear Perfil Personalizado</p>
          <input
            value={customName}
            onChange={(e) => setCustomName(e.target.value)}
            className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-slate-100"
          />
          <div className="grid grid-cols-3 gap-1.5">
            <input type="number" value={customW} onChange={(e) => setCustomW(Number(e.target.value))} className="bg-slate-950 border border-slate-700 rounded px-2 py-1" placeholder="Ancho" />
            <input type="number" value={customH} onChange={(e) => setCustomH(Number(e.target.value))} className="bg-slate-950 border border-slate-700 rounded px-2 py-1" placeholder="Alto" />
            <input type="number" value={customFps} onChange={(e) => setCustomFps(Number(e.target.value))} className="bg-slate-950 border border-slate-700 rounded px-2 py-1" placeholder="FPS" />
          </div>
          <button
            onClick={() => {
              const id = `custom_${customName.toLowerCase().replace(/[^a-z0-9]+/g, '_')}`
              onSaveCustomProfile({
                id,
                name: customName,
                platform: 'custom',
                width: customW,
                height: customH,
                fps: customFps,
                aspect_ratio: `${customW}:${customH}`,
                reframe_mode: customH > customW ? 'smart_reframe' : 'fit',
              })
              setSelectedProfileId(id)
              setShowCustomForm(false)
            }}
            className="w-full py-1.5 rounded bg-indigo-600 hover:bg-indigo-500 text-white font-semibold"
          >
            Guardar Perfil
          </button>
        </div>
      )}

      {/* Multi-Platform Batch Export */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-2.5 space-y-2">
        <span className="font-semibold text-slate-200 flex items-center gap-1.5">
          <Layers className="w-3.5 h-3.5 text-pink-400" /> Exportación Multi-Plataforma
        </span>
        <div className="flex flex-wrap gap-1">
          {profiles.slice(0, 8).map((p) => {
            const active = batchIds.includes(p.id)
            return (
              <button
                key={p.id}
                onClick={() => toggleBatch(p.id)}
                className={`px-2 py-0.5 rounded text-[10px] border transition ${
                  active
                    ? 'bg-pink-500/20 border-pink-500/50 text-pink-200'
                    : 'bg-slate-950 border-slate-800 text-slate-400'
                }`}
              >
                {p.id}
              </button>
            )
          })}
        </div>
        <button
          onClick={() => batchIds.length && onExportBatch(batchIds)}
          disabled={batchIds.length === 0}
          className="w-full py-1.5 rounded bg-pink-600/25 hover:bg-pink-600/40 border border-pink-500/40 text-pink-100 font-semibold disabled:opacity-40"
        >
          Exportar {batchIds.length} Versiones a la Vez
        </button>
      </div>

      {/* Render Queue & Verified Outputs */}
      <div className="space-y-1.5">
        <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
          Cola de Render y Verificación ({jobs.length})
        </p>
        {jobs.map((job) => {
          const outPath: string | undefined = job.result?.output_path
          const filename = outPath ? outPath.split(/[\\/]/).pop() : undefined
          const integrityOk = job.result?.integrity?.ok
          return (
            <div key={job.id} className="bg-slate-900/90 border border-slate-800 rounded-lg p-2 space-y-1.5">
              <div className="flex items-center justify-between gap-1">
                <span className="font-medium text-slate-200 truncate">{job.label}</span>
                <span
                  className={`text-[10px] font-mono ${
                    job.status === 'completed'
                      ? 'text-emerald-400'
                      : job.status === 'failed'
                        ? 'text-rose-400'
                        : 'text-sky-400'
                  }`}
                >
                  {job.status === 'running' ? `${job.progress.toFixed(0)}%` : job.status}
                </span>
              </div>
              <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                <div
                  className={`h-full transition-all ${
                    job.status === 'failed' ? 'bg-rose-500' : job.status === 'completed' ? 'bg-emerald-500' : 'bg-indigo-500'
                  }`}
                  style={{ width: `${job.progress}%` }}
                />
              </div>
              {job.status === 'completed' && (
                <div className="flex items-center justify-between text-[10px] text-slate-400">
                  <span className="flex items-center gap-1 text-emerald-300">
                    {integrityOk ? <ShieldCheck className="w-3.5 h-3.5" /> : <CheckCircle2 className="w-3.5 h-3.5" />}
                    {job.result?.encoder_used || 'Verificado'}
                    {job.result?.duration ? ` · ${Number(job.result.duration).toFixed(1)}s` : ''}
                  </span>
                  {filename && (
                    <a
                      href={`/api/exports/file/${encodeURIComponent(filename)}`}
                      target="_blank"
                      rel="noreferrer"
                      className="text-indigo-300 hover:underline flex items-center gap-0.5"
                    >
                      Abrir <ExternalLink className="w-3 h-3" />
                    </a>
                  )}
                </div>
              )}
              {job.error && <p className="text-[10px] text-rose-400">{job.error}</p>}
            </div>
          )
        })}
      </div>
    </div>
  )
}
