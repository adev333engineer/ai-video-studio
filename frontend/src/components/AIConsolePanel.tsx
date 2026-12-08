import React, { useState } from 'react'
import { Bot, CheckCircle2, Flame, Play, Send, Sparkles, Terminal } from 'lucide-react'
import type { OperationLogEntry, Recommendation, TimelineMarker } from '../types/studio'

interface AIConsolePanelProps {
  recommendations: Recommendation[]
  highlights: TimelineMarker[]
  logs: OperationLogEntry[]
  busyAction: string | null
  onExecuteInstruction: (prompt: string) => void
  onApplyRecommendation: (rec: Recommendation) => void
  onCreateVerticalFromHighlight: (mk: TimelineMarker) => void
  onRefreshRecommendations: () => void
  onSeek: (time: number) => void
}

const QUICK_PROMPTS = [
  'Analiza los medios, elimina silencios, mejora el audio y añade transiciones',
  'Genera subtítulos estilo TikTok y crea clips verticales de los mejores momentos',
  'Aplica color gaming HDR, añade intro y outro, y exporta para YouTube',
]

export const AIConsolePanel: React.FC<AIConsolePanelProps> = ({
  recommendations,
  highlights,
  logs,
  busyAction,
  onExecuteInstruction,
  onApplyRecommendation,
  onCreateVerticalFromHighlight,
  onRefreshRecommendations,
  onSeek,
}) => {
  const [prompt, setPrompt] = useState('')

  return (
    <div className="flex flex-col h-full p-2.5 gap-2.5 overflow-hidden text-xs">
      {/* Natural Language Command Input */}
      <div className="bg-slate-900 border border-indigo-500/35 rounded-lg p-2.5 space-y-2">
        <div className="flex items-center justify-between">
          <span className="font-semibold text-indigo-300 flex items-center gap-1.5">
            <Bot className="w-4 h-4" /> Consola de Operaciones IA
          </span>
          <span className="text-[10px] text-slate-400">API · MCP · CLI</span>
        </div>

        <textarea
          rows={3}
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Escribe una orden autónoma (ej: Elimina silencios, mejora el audio, genera subtítulos TikTok y crea un clip vertical)..."
          className="w-full bg-slate-950 border border-slate-700 rounded-md p-2 text-xs text-slate-100 placeholder:text-slate-500 resize-none focus:outline-none focus:border-indigo-500"
        />

        <div className="flex gap-1.5">
          <button
            onClick={() => {
              if (!prompt.trim()) return
              onExecuteInstruction(prompt.trim())
              setPrompt('')
            }}
            disabled={!prompt.trim() || !!busyAction}
            className="flex-1 py-1.5 rounded-md bg-indigo-600 hover:bg-indigo-500 text-white font-semibold flex items-center justify-center gap-1.5 disabled:opacity-40 transition"
          >
            <Send className="w-3.5 h-3.5" /> Ejecutar Plan IA
          </button>
        </div>

        <div className="flex flex-wrap gap-1">
          {QUICK_PROMPTS.map((qp, i) => (
            <button
              key={i}
              onClick={() => setPrompt(qp)}
              className="text-[10px] px-2 py-0.5 rounded bg-slate-800/90 hover:bg-slate-700 text-slate-300 truncate max-w-full"
            >
              ⚡ {qp.slice(0, 44)}...
            </button>
          ))}
        </div>
      </div>

      {/* Scrollable Recommendations, Highlights & Live Operation Log */}
      <div className="flex-1 overflow-y-auto space-y-3 pr-0.5">
        {/* Highlights */}
        {highlights.length > 0 && (
          <div className="space-y-1.5">
            <p className="text-[10px] font-semibold uppercase tracking-wider text-amber-300 flex items-center gap-1">
              <Flame className="w-3.5 h-3.5" /> Mejores Momentos Detectados ({highlights.length})
            </p>
            {highlights.map((hl) => (
              <div key={hl.id} className="bg-amber-500/10 border border-amber-500/30 rounded-lg p-2 space-y-1">
                <div className="flex items-center justify-between">
                  <button onClick={() => onSeek(hl.time)} className="font-semibold text-amber-200 hover:underline text-left">
                    {hl.label}
                  </button>
                  <span className="font-mono text-[10px] text-amber-300">
                    {hl.time.toFixed(1)}s–{(hl.end_time ?? hl.time + 10).toFixed(1)}s
                  </span>
                </div>
                {hl.metadata?.reason && <p className="text-[10px] text-slate-300">{hl.metadata.reason}</p>}
                <button
                  onClick={() => onCreateVerticalFromHighlight(hl)}
                  disabled={!!busyAction}
                  className="w-full py-1 rounded bg-pink-600 hover:bg-pink-500 text-white text-[11px] font-semibold flex items-center justify-center gap-1 disabled:opacity-40"
                >
                  <Play className="w-3 h-3" /> Exportar Short 9:16 (TikTok)
                </button>
              </div>
            ))}
          </div>
        )}

        {/* Recommendations */}
        <div className="space-y-1.5">
          <div className="flex items-center justify-between">
            <p className="text-[10px] font-semibold uppercase tracking-wider text-violet-300 flex items-center gap-1">
              <Sparkles className="w-3.5 h-3.5" /> Recomendaciones IA ({recommendations.length})
            </p>
            <button onClick={onRefreshRecommendations} className="text-[10px] text-slate-400 hover:text-white">
              Actualizar
            </button>
          </div>
          {recommendations.length === 0 ? (
            <p className="text-[11px] text-slate-500">Pulsa "Analizar IA" para obtener sugerencias inteligentes.</p>
          ) : (
            recommendations.map((rec) => (
              <div key={rec.id} className="bg-slate-900/80 border border-slate-800 rounded-lg p-2 space-y-1">
                <div className="flex items-center justify-between gap-1">
                  <span className="font-medium text-slate-100">{rec.title}</span>
                  <span
                    className={`text-[9px] px-1.5 py-0.5 rounded uppercase font-bold ${
                      rec.priority === 'high'
                        ? 'bg-rose-500/20 text-rose-300'
                        : 'bg-sky-500/20 text-sky-300'
                    }`}
                  >
                    {rec.priority}
                  </span>
                </div>
                <p className="text-[10px] text-slate-400">{rec.description}</p>
                <button
                  onClick={() => onApplyRecommendation(rec)}
                  disabled={!!busyAction}
                  className="px-2 py-0.5 rounded bg-violet-600/30 hover:bg-violet-600/50 border border-violet-500/40 text-violet-200 text-[10px] font-semibold"
                >
                  Aplicar mejora
                </button>
              </div>
            ))
          )}
        </div>

        {/* Live Operation Log */}
        <div className="space-y-1">
          <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1">
            <Terminal className="w-3.5 h-3.5" /> Registro de Operaciones ({logs.length})
          </p>
          <div className="bg-slate-950 border border-slate-800 rounded-lg p-2 space-y-1 max-h-48 overflow-y-auto font-mono text-[10px]">
            {logs.slice(-25).reverse().map((entry) => (
              <div key={entry.id} className="flex items-start gap-1.5 border-b border-slate-900 pb-1">
                <CheckCircle2
                  className={`w-3 h-3 mt-0.5 shrink-0 ${
                    entry.status === 'ok' ? 'text-emerald-400' : 'text-rose-400'
                  }`}
                />
                <div className="min-w-0">
                  <span className="text-indigo-300">[{entry.source}]</span>{' '}
                  <span className="text-slate-200 font-semibold">{entry.action}</span>
                  {entry.message && <p className="text-slate-400 break-words">{entry.message}</p>}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
