import React, { useRef, useState } from 'react'
import {
  Film,
  FolderOpen,
  Image as ImageIcon,
  Music,
  Plus,
  Sparkles,
  Trash2,
  Upload,
} from 'lucide-react'
import type { MediaAsset } from '../types/studio'

interface MediaBinPanelProps {
  assets: MediaAsset[]
  busyAction: string | null
  onUploadFiles: (files: FileList) => void
  onImportFolder: (folderPath: string) => void
  onAddToTimeline: (asset: MediaAsset) => void
  onAnalyzeAsset: (assetId: string) => void
  onDeleteAsset: (assetId: string) => void
}

export const MediaBinPanel: React.FC<MediaBinPanelProps> = ({
  assets,
  busyAction,
  onUploadFiles,
  onImportFolder,
  onAddToTimeline,
  onAnalyzeAsset,
  onDeleteAsset,
}) => {
  const [filter, setFilter] = useState<'all' | 'video' | 'audio' | 'image'>('all')
  const [folderInput, setFolderInput] = useState('')
  const fileRef = useRef<HTMLInputElement>(null)

  const filtered = assets.filter((a) => filter === 'all' || a.media_type === filter)

  return (
    <div className="flex flex-col h-full gap-2.5 p-2.5 overflow-hidden">
      {/* Upload + Folder Import */}
      <div className="flex gap-1.5">
        <button
          onClick={() => fileRef.current?.click()}
          className="flex-1 flex items-center justify-center gap-1.5 py-1.5 px-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition"
        >
          <Upload className="w-3.5 h-3.5" />
          Importar Archivo
        </button>
        <input
          ref={fileRef}
          type="file"
          multiple
          accept="video/*,audio/*,image/*"
          className="hidden"
          onChange={(e) => {
            if (e.target.files?.length) onUploadFiles(e.target.files)
            e.target.value = ''
          }}
        />
      </div>

      <div className="flex gap-1">
        <input
          value={folderInput}
          onChange={(e) => setFolderInput(e.target.value)}
          placeholder="Ruta carpeta local (ej: test_assets)"
          className="flex-1 bg-slate-900 border border-slate-700/80 rounded-md px-2 py-1 text-[11px] text-slate-200 placeholder:text-slate-500 focus:outline-none focus:border-indigo-500"
        />
        <button
          onClick={() => {
            if (folderInput.trim()) onImportFolder(folderInput.trim())
          }}
          disabled={!folderInput.trim() || !!busyAction}
          title="Importar y analizar carpeta completa"
          className="px-2 py-1 rounded-md bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 text-xs disabled:opacity-40 transition"
        >
          <FolderOpen className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Category Filter Pills */}
      <div className="grid grid-cols-4 gap-1 bg-slate-900/90 p-0.5 rounded-lg border border-slate-800 text-[11px]">
        {(['all', 'video', 'audio', 'image'] as const).map((tab) => (
          <button
            key={tab}
            onClick={() => setFilter(tab)}
            className={`py-1 rounded-md capitalize font-medium transition ${
              filter === tab ? 'bg-slate-700 text-white' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            {tab === 'all' ? `Todos (${assets.length})` : tab}
          </button>
        ))}
      </div>

      {/* Asset List */}
      <div className="flex-1 overflow-y-auto space-y-2 pr-0.5">
        {filtered.length === 0 && (
          <div className="h-36 border border-dashed border-slate-800 rounded-xl flex flex-col items-center justify-center text-center p-4 text-slate-500 text-xs">
            <Film className="w-6 h-6 mb-1.5 opacity-50" />
            <p>Sin recursos multimedia</p>
            <p className="text-[11px] text-slate-600 mt-0.5">Sube vídeos/audios o importa una carpeta local</p>
          </div>
        )}

        {filtered.map((asset) => (
          <div
            key={asset.id}
            className="group bg-slate-900/75 hover:bg-slate-900 border border-slate-800 hover:border-slate-700 rounded-lg p-2 transition"
          >
            <div className="flex gap-2 items-start">
              <div className="w-16 h-11 rounded-md bg-slate-950 border border-slate-800 overflow-hidden shrink-0 flex items-center justify-center relative">
                {asset.thumbnail_path ? (
                  <img
                    src={`/api/media/${asset.id}/thumbnail`}
                    alt={asset.name}
                    className="w-full h-full object-cover"
                  />
                ) : asset.media_type === 'audio' ? (
                  <Music className="w-5 h-5 text-amber-400" />
                ) : (
                  <ImageIcon className="w-5 h-5 text-emerald-400" />
                )}
                <span className="absolute bottom-0.5 right-0.5 bg-black/80 text-[9px] px-1 rounded text-slate-200 font-mono">
                  {asset.duration.toFixed(1)}s
                </span>
              </div>

              <div className="min-w-0 flex-1">
                <p className="text-xs font-medium text-slate-100 truncate" title={asset.name}>
                  {asset.name}
                </p>
                <div className="flex flex-wrap items-center gap-1 mt-1">
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-indigo-500/15 text-indigo-300 border border-indigo-500/25">
                    {asset.category}
                  </span>
                  {asset.width > 0 && (
                    <span className="text-[10px] text-slate-400 font-mono">
                      {asset.width}×{asset.height}
                    </span>
                  )}
                </div>
              </div>
            </div>

            <div className="flex items-center justify-between gap-1 mt-2 pt-1.5 border-t border-slate-800/80">
              <button
                onClick={() => onAddToTimeline(asset)}
                className="flex-1 flex items-center justify-center gap-1 py-1 rounded bg-slate-800 hover:bg-indigo-600 text-[11px] font-medium text-slate-200 hover:text-white transition"
              >
                <Plus className="w-3 h-3" /> Timeline
              </button>
              <button
                onClick={() => onAnalyzeAsset(asset.id)}
                disabled={!!busyAction}
                title="Analizar escenas, silencios y highlights"
                className="px-2 py-1 rounded bg-slate-800 hover:bg-violet-600/80 text-[11px] text-violet-300 hover:text-white transition disabled:opacity-40"
              >
                <Sparkles className="w-3 h-3" />
              </button>
              <button
                onClick={() => onDeleteAsset(asset.id)}
                title="Eliminar recurso"
                className="px-2 py-1 rounded bg-slate-800 hover:bg-rose-600/80 text-[11px] text-slate-400 hover:text-white transition"
              >
                <Trash2 className="w-3 h-3" />
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
