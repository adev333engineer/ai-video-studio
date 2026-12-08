import React from 'react'
import {
  Cpu,
  Download,
  Film,
  FolderPlus,
  History,
  Redo2,
  Save,
  Scissors,
  Sparkles,
  Type,
  Undo2,
  VolumeX,
  Wand2,
  Wifi,
  WifiOff,
} from 'lucide-react'
import type { HardwareInfo, Project } from '../types/studio'

interface TopToolbarProps {
  project: Project
  hardware: HardwareInfo | null
  wsConnected: boolean
  selectedClipId: string | null
  busyAction: string | null
  onNewProject: () => void
  onSaveProject: () => void
  onRecoverProject: () => void
  onUndo: () => void
  onRedo: () => void
  onSplitAtPlayhead: () => void
  onRemoveSilences: () => void
  onAddTextOverlay: () => void
  onAddIntro: () => void
  onAnalyzeAll: () => void
  onSwitchAspect: (preset: 'youtube' | 'tiktok' | 'square') => void
  onOpenExport: () => void
}

export const TopToolbar: React.FC<TopToolbarProps> = ({
  project,
  hardware,
  wsConnected,
  selectedClipId,
  busyAction,
  onNewProject,
  onSaveProject,
  onRecoverProject,
  onUndo,
  onRedo,
  onSplitAtPlayhead,
  onRemoveSilences,
  onAddTextOverlay,
  onAddIntro,
  onAnalyzeAll,
  onSwitchAspect,
  onOpenExport,
}) => {
  const isVertical = project.settings.height > project.settings.width
  const isSquare = project.settings.width === project.settings.height

  return (
    <header className="h-13 shrink-0 bg-[#0d1322] border-b border-slate-800/90 px-3 flex items-center justify-between gap-2 select-none">
      {/* Brand + Project */}
      <div className="flex items-center gap-2.5 min-w-0">
        <div className="flex items-center gap-2 bg-gradient-to-r from-indigo-600/25 to-violet-600/25 border border-indigo-500/40 rounded-lg px-2.5 py-1">
          <Film className="w-4 h-4 text-indigo-400" />
          <span className="font-bold text-sm tracking-tight text-white">AI Video Studio</span>
        </div>

        <div className="hidden xl:flex flex-col min-w-0">
          <span className="text-xs font-semibold text-slate-200 truncate max-w-[180px]">{project.name}</span>
          <span className="text-[10px] text-slate-400">
            {project.settings.width}×{project.settings.height} · {project.settings.fps}fps · {project.total_duration.toFixed(1)}s
          </span>
        </div>

        <div className="h-5 w-px bg-slate-800 mx-0.5" />

        <button onClick={onNewProject} title="Nuevo proyecto" className="p-1.5 rounded-md hover:bg-slate-800 text-slate-300 hover:text-white transition">
          <FolderPlus className="w-4 h-4" />
        </button>
        <button onClick={onSaveProject} title="Guardar proyecto y snapshot" className="p-1.5 rounded-md hover:bg-slate-800 text-slate-300 hover:text-white transition">
          <Save className="w-4 h-4" />
        </button>
        <button onClick={onRecoverProject} title="Recuperar último autoguardado" className="p-1.5 rounded-md hover:bg-slate-800 text-slate-300 hover:text-amber-300 transition">
          <History className="w-4 h-4" />
        </button>
      </div>

      {/* Center Editing Tools */}
      <div className="flex items-center gap-1 bg-slate-900/80 border border-slate-800 rounded-lg px-1.5 py-1">
        <button
          onClick={onUndo}
          disabled={!project.history?.undo_count}
          title="Deshacer (Ctrl+Z)"
          className="flex items-center gap-1 px-2 py-1 rounded text-xs text-slate-300 hover:bg-slate-800 disabled:opacity-35 transition"
        >
          <Undo2 className="w-3.5 h-3.5" />
          <span className="text-[10px] text-slate-500">{project.history?.undo_count ?? 0}</span>
        </button>
        <button
          onClick={onRedo}
          disabled={!project.history?.redo_count}
          title="Rehacer (Ctrl+Y)"
          className="flex items-center gap-1 px-2 py-1 rounded text-xs text-slate-300 hover:bg-slate-800 disabled:opacity-35 transition"
        >
          <Redo2 className="w-3.5 h-3.5" />
          <span className="text-[10px] text-slate-500">{project.history?.redo_count ?? 0}</span>
        </button>

        <div className="h-4 w-px bg-slate-800 mx-1" />

        <button
          onClick={onSplitAtPlayhead}
          disabled={!selectedClipId}
          title="Dividir clip en el cabezal (S)"
          className="flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-medium text-slate-200 hover:bg-slate-800 disabled:opacity-35 transition"
        >
          <Scissors className="w-3.5 h-3.5 text-sky-400" />
          <span className="hidden md:inline">Dividir</span>
        </button>

        <button
          onClick={onRemoveSilences}
          disabled={!!busyAction}
          title="Detectar y eliminar silencios automáticamente"
          className="flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-medium text-slate-200 hover:bg-slate-800 disabled:opacity-40 transition"
        >
          <VolumeX className="w-3.5 h-3.5 text-rose-400" />
          <span className="hidden lg:inline">Quitar Silencios</span>
        </button>

        <button
          onClick={onAddTextOverlay}
          title="Añadir texto / título en el cabezal"
          className="flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-medium text-slate-200 hover:bg-slate-800 transition"
        >
          <Type className="w-3.5 h-3.5 text-emerald-400" />
          <span className="hidden lg:inline">Texto</span>
        </button>

        <button
          onClick={onAddIntro}
          title="Añadir tarjeta Intro profesional"
          className="flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-medium text-slate-200 hover:bg-slate-800 transition"
        >
          <Wand2 className="w-3.5 h-3.5 text-violet-400" />
          <span className="hidden xl:inline">Intro</span>
        </button>

        <button
          onClick={onAnalyzeAll}
          disabled={!!busyAction}
          title="Analizar medios con IA local (escenas, highlights, silencios, recomendaciones)"
          className="flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-medium bg-indigo-500/15 text-indigo-300 border border-indigo-500/30 hover:bg-indigo-500/25 disabled:opacity-40 transition"
        >
          <Sparkles className="w-3.5 h-3.5" />
          <span className="hidden md:inline">Analizar IA</span>
        </button>
      </div>

      {/* Right: Aspect Switcher, Status & Export */}
      <div className="flex items-center gap-2">
        <div className="hidden sm:flex items-center bg-slate-900 border border-slate-800 rounded-lg p-0.5 text-[11px]">
          <button
            onClick={() => onSwitchAspect('youtube')}
            className={`px-2 py-1 rounded-md font-medium transition ${
              !isVertical && !isSquare ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'
            }`}
          >
            16:9 YT
          </button>
          <button
            onClick={() => onSwitchAspect('tiktok')}
            className={`px-2 py-1 rounded-md font-medium transition ${
              isVertical ? 'bg-pink-600 text-white' : 'text-slate-400 hover:text-white'
            }`}
          >
            9:16 TT/IG
          </button>
          <button
            onClick={() => onSwitchAspect('square')}
            className={`px-2 py-1 rounded-md font-medium transition ${
              isSquare ? 'bg-amber-600 text-white' : 'text-slate-400 hover:text-white'
            }`}
          >
            1:1 IG
          </button>
        </div>

        <div
          title={hardware?.nvenc_h264 ? 'NVIDIA RTX NVENC activo' : 'Codificador CPU libx264'}
          className={`hidden xl:flex items-center gap-1 text-[11px] px-2 py-1 rounded-md border ${
            hardware?.nvenc_h264
              ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
              : 'bg-slate-800 border-slate-700 text-slate-400'
          }`}
        >
          <Cpu className="w-3.5 h-3.5" />
          <span>{hardware?.nvenc_h264 ? 'NVENC GPU' : 'CPU'}</span>
        </div>

        <div
          title={wsConnected ? 'WebSocket Live Sync conectado (control directo de Antigravity activo)' : 'Desconectado'}
          className={`flex items-center gap-1 text-[11px] px-2 py-1 rounded-md border ${
            wsConnected
              ? 'bg-sky-500/10 border-sky-500/30 text-sky-300'
              : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
          }`}
        >
          {wsConnected ? <Wifi className="w-3.5 h-3.5" /> : <WifiOff className="w-3.5 h-3.5" />}
          <span className="hidden lg:inline">{wsConnected ? 'Live' : 'Offline'}</span>
        </div>

        <button
          onClick={onOpenExport}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white shadow-md shadow-indigo-950/50 transition"
        >
          <Download className="w-3.5 h-3.5" />
          <span>Exportar</span>
        </button>
      </div>
    </header>
  )
}
