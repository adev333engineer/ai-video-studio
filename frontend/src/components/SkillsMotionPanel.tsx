import React, { useEffect, useState } from 'react'
import {
  Activity,
  Flame,
  Layers,
  Play,
  RefreshCw,
  Sparkles,
  Volume2,
  Wand2,
  Zap,
} from 'lucide-react'
import { api } from '../api/client'
import type {
  MotionCatalogItem,
  SfxCatalogItem,
  SkillInfo,
  StudioTemplate,
  TelemetryReport,
} from '../types/studio'

interface SkillsMotionPanelProps {
  playhead: number
  selectedClipId: string | null
  busyAction: string | null
  onRunSkill: (skillId: string, params?: Record<string, any>) => Promise<any>
  onOrchestrate: (goal: string, skillIds?: string[]) => Promise<any>
  onCreateMotionGraphic: (payload: Record<string, any>) => Promise<any>
  onAddImpactMoment: (payload: Record<string, any>) => Promise<any>
  onAddSfx: (payload: Record<string, any>) => Promise<any>
  onApplyTemplate: (templateId: string, payload: Record<string, any>) => Promise<any>
  onRunMacro: (macroId: string) => Promise<any>
}

export const SkillsMotionPanel: React.FC<SkillsMotionPanelProps> = ({
  playhead,
  selectedClipId,
  busyAction,
  onRunSkill,
  onOrchestrate,
  onCreateMotionGraphic,
  onAddImpactMoment,
  onAddSfx,
  onApplyTemplate,
  onRunMacro,
}) => {
  const [subTab, setSubTab] = useState<'skills' | 'motion' | 'templates'>('motion')
  const [skills, setSkills] = useState<SkillInfo[]>([])
  const [mgCatalog, setMgCatalog] = useState<MotionCatalogItem[]>([])
  const [sfxCatalog, setSfxCatalog] = useState<SfxCatalogItem[]>([])
  const [templates, setTemplates] = useState<StudioTemplate[]>([])
  const [telemetry, setTelemetry] = useState<TelemetryReport | null>(null)
  const [lastOutput, setLastOutput] = useState<string>('')

  // Orchestrator state
  const [goal, setGoal] = useState('Edita este gameplay en estilo hype con subtítulos gaming_neon y efecto de impacto')
  const [selectedSkills, setSelectedSkills] = useState<string[]>(['gameplay_editing', 'advanced_subtitles'])

  // Motion Graphic form state
  const [mgType, setMgType] = useState('impact_title')
  const [mgTitle, setMgTitle] = useState('PERFECT TIMING')
  const [mgSubtitle, setMgSubtitle] = useState('JUGADA MAESTRA')
  const [mgAccent, setMgAccent] = useState('#FACC15')
  const [mgPos, setMgPos] = useState('center')
  const [mgDuration, setMgDuration] = useState(2.4)
  const [mgParticles, setMgParticles] = useState(true)
  const [mgSfx, setMgSfx] = useState('impact_boom')

  // Template filter state
  const [tplCategory, setTplCategory] = useState<string>('all')

  const loadCatalogs = async () => {
    try {
      const [sk, mot, tpl, tel] = await Promise.all([
        api.listSkills(),
        api.getMotionCatalog(),
        api.listTemplates(),
        api.getTelemetryReport(),
      ])
      setSkills(sk.skills || [])
      setMgCatalog(mot.motion_graphics || [])
      setSfxCatalog(mot.sfx || [])
      setTemplates(tpl.templates || [])
      setTelemetry(tel)
    } catch {
      // handled silently until backend responds
    }
  }

  useEffect(() => {
    loadCatalogs()
  }, [])

  const toggleSkill = (id: string) => {
    setSelectedSkills((prev) => (prev.includes(id) ? prev.filter((s) => s !== id) : [...prev, id]))
  }

  const filteredTemplates =
    tplCategory === 'all' ? templates : templates.filter((t) => t.category === tplCategory)

  const categories = Array.from(new Set(templates.map((t) => t.category)))

  return (
    <div className="flex flex-col h-full overflow-hidden text-xs">
      {/* Sub-tab bar */}
      <div className="grid grid-cols-3 border-b border-slate-800 bg-slate-950/60 text-[10px] font-semibold">
        {[
          { id: 'motion', label: 'Motion & SFX', icon: Sparkles },
          { id: 'skills', label: 'Skills IA', icon: Wand2 },
          { id: 'templates', label: 'Plantillas', icon: Layers },
        ].map((t) => {
          const Icon = t.icon
          return (
            <button
              key={t.id}
              onClick={() => setSubTab(t.id as any)}
              className={`py-2 flex items-center justify-center gap-1 border-b-2 transition ${
                subTab === t.id
                  ? 'border-fuchsia-500 text-fuchsia-200 bg-fuchsia-950/25'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              <Icon className="w-3 h-3" /> {t.label}
            </button>
          )
        })}
      </div>

      <div className="flex-1 overflow-y-auto p-2.5 space-y-2.5">
        {/* TAB 1: MOTION GRAPHICS & PROCEDURAL SFX */}
        {subTab === 'motion' && (
          <>
            {/* One-Click Flagship Impact Combo */}
            <div className="bg-gradient-to-br from-fuchsia-950/60 via-slate-900 to-amber-950/40 border border-fuchsia-500/40 rounded-lg p-2.5 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-bold text-fuchsia-200 flex items-center gap-1">
                  <Flame className="w-3.5 h-3.5 text-amber-400" /> Impacto Sincronizado (1 Clic)
                </span>
                <span className="text-[10px] font-mono text-slate-400">@{playhead.toFixed(1)}s</span>
              </div>
              <p className="text-[10px] text-slate-300 leading-relaxed">
                Genera título animado con físicas de resorte + partículas + camera shake + flash + boom SFX sincronizados.
              </p>
              <button
                disabled={!!busyAction}
                onClick={async () => {
                  const res = await onAddImpactMoment({
                    text: mgTitle || 'PERFECT TIMING',
                    subtitle_text: mgSubtitle,
                    timeline_start: Number(playhead.toFixed(2)),
                    duration: mgDuration,
                    clip_id: selectedClipId,
                    accent_color: mgAccent,
                    particles: mgParticles,
                    camera_shake: true,
                    impact_flash: true,
                    sfx: mgSfx || 'impact_boom',
                    position: mgPos,
                  })
                  if (res?.ok) setLastOutput(`Combo '${mgTitle}' añadido en ${playhead.toFixed(1)}s`)
                }}
                className="w-full py-1.5 rounded-md bg-gradient-to-r from-fuchsia-600 to-amber-500 hover:from-fuchsia-500 hover:to-amber-400 text-white font-bold text-[11px] flex items-center justify-center gap-1.5 shadow disabled:opacity-40 transition"
              >
                <Zap className="w-3.5 h-3.5" /> Insertar Combo "{mgTitle || 'PERFECT TIMING'}"
              </button>
            </div>

            {/* Custom Programmatic Motion Graphic Builder */}
            <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-2.5 space-y-2">
              <p className="text-[11px] font-semibold text-slate-200 flex items-center justify-between">
                <span>Generador Motion Graphics (RGBA Alfa)</span>
                <span className="text-[10px] text-fuchsia-300 font-mono">{mgCatalog.length} tipos</span>
              </p>

              <select
                value={mgType}
                onChange={(e) => setMgType(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-[11px] text-slate-100"
              >
                {mgCatalog.map((item) => (
                  <option key={item.type} value={item.type}>
                    [{item.category}] {item.name}
                  </option>
                ))}
              </select>

              <input
                value={mgTitle}
                onChange={(e) => setMgTitle(e.target.value)}
                placeholder="Texto principal (ej: PERFECT TIMING)"
                className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-[11px] text-slate-100"
              />
              <input
                value={mgSubtitle}
                onChange={(e) => setMgSubtitle(e.target.value)}
                placeholder="Subtítulo / Etiqueta (opcional)"
                className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-[11px] text-slate-100"
              />

              <div className="grid grid-cols-3 gap-1.5">
                <select
                  value={mgPos}
                  onChange={(e) => setMgPos(e.target.value)}
                  className="bg-slate-950 border border-slate-700 rounded px-1.5 py-1 text-[10px] text-slate-200"
                >
                  {['center', 'top', 'bottom', 'top_left', 'top_right', 'bottom_left', 'bottom_right'].map((p) => (
                    <option key={p} value={p}>
                      {p}
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  step={0.2}
                  min={0.6}
                  max={10}
                  value={mgDuration}
                  onChange={(e) => setMgDuration(Number(e.target.value))}
                  title="Duración (s)"
                  className="bg-slate-950 border border-slate-700 rounded px-1.5 py-1 text-[10px] text-slate-200 font-mono"
                />
                <input
                  type="color"
                  value={mgAccent}
                  onChange={(e) => setMgAccent(e.target.value)}
                  title="Color acento"
                  className="w-full h-7 bg-slate-950 border border-slate-700 rounded cursor-pointer"
                />
              </div>

              <div className="flex items-center justify-between gap-2">
                <label className="flex items-center gap-1.5 text-[10px] text-slate-300 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={mgParticles}
                    onChange={(e) => setMgParticles(e.target.checked)}
                    className="accent-fuchsia-500"
                  />
                  Partículas
                </label>
                <select
                  value={mgSfx}
                  onChange={(e) => setMgSfx(e.target.value)}
                  className="bg-slate-950 border border-slate-700 rounded px-1.5 py-0.5 text-[10px] text-slate-200"
                >
                  <option value="">Sin SFX</option>
                  {sfxCatalog.map((s) => (
                    <option key={s.type} value={s.type}>
                      SFX: {s.type}
                    </option>
                  ))}
                </select>
              </div>

              <button
                disabled={!!busyAction}
                onClick={async () => {
                  const res = await onCreateMotionGraphic({
                    graphic_type: mgType,
                    title: mgTitle,
                    subtitle: mgSubtitle,
                    timeline_start: Number(playhead.toFixed(2)),
                    duration: mgDuration,
                    accent_color: mgAccent,
                    position: mgPos,
                    particles: mgParticles,
                    sfx: mgSfx || null,
                  })
                  if (res?.ok) setLastOutput(`Motion Graphic '${mgType}' renderizado con alfa real`)
                }}
                className="w-full py-1.5 rounded-md bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-[11px] flex items-center justify-center gap-1.5 disabled:opacity-40 transition"
              >
                <Sparkles className="w-3.5 h-3.5" /> Renderizar y Añadir al Timeline
              </button>
            </div>

            {/* Procedural SFX Soundboard */}
            <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-2.5 space-y-2">
              <p className="text-[11px] font-semibold text-amber-300 flex items-center gap-1.5">
                <Volume2 className="w-3.5 h-3.5" /> Efectos de Sonido Procedurales (48kHz)
              </p>
              <div className="flex flex-wrap gap-1.5">
                {sfxCatalog.map((s) => (
                  <button
                    key={s.type}
                    disabled={!!busyAction}
                    onClick={async () => {
                      const res = await onAddSfx({
                        sfx_type: s.type,
                        timeline_start: Number(playhead.toFixed(2)),
                      })
                      if (res?.ok) setLastOutput(`SFX '${s.type}' insertado en ${playhead.toFixed(1)}s`)
                    }}
                    title={s.description}
                    className="px-2 py-1 rounded bg-amber-500/15 hover:bg-amber-500/30 border border-amber-500/35 text-amber-200 text-[10px] font-medium transition disabled:opacity-40"
                  >
                    + {s.type}
                  </button>
                ))}
              </div>
            </div>
          </>
        )}

        {/* TAB 2: SPECIALIZED SKILLS & MULTI-SKILL ORCHESTRATOR */}
        {subTab === 'skills' && (
          <>
            <div className="bg-slate-900/90 border border-indigo-500/35 rounded-lg p-2.5 space-y-2">
              <p className="text-[11px] font-bold text-indigo-200 flex items-center gap-1.5">
                <Wand2 className="w-3.5 h-3.5 text-indigo-400" /> Orquestador Multi-Skill
              </p>
              <textarea
                rows={2}
                value={goal}
                onChange={(e) => setGoal(e.target.value)}
                placeholder="Describe el resultado editorial deseado..."
                className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1.5 text-[11px] text-slate-100 resize-none"
              />
              <div className="flex flex-wrap gap-1">
                {skills.map((sk) => {
                  const active = selectedSkills.includes(sk.id)
                  return (
                    <button
                      key={sk.id}
                      onClick={() => toggleSkill(sk.id)}
                      className={`px-2 py-0.5 rounded-full text-[10px] border transition ${
                        active
                          ? 'bg-indigo-600/35 border-indigo-400 text-white'
                          : 'bg-slate-950 border-slate-700 text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      {sk.id}
                    </button>
                  )
                })}
              </div>
              <button
                disabled={!!busyAction || selectedSkills.length === 0}
                onClick={async () => {
                  const res = await onOrchestrate(goal, selectedSkills)
                  if (res?.ok) {
                    setLastOutput(`Orquestación completada (${selectedSkills.join(' → ')})`)
                    loadCatalogs()
                  }
                }}
                className="w-full py-1.5 rounded-md bg-gradient-to-r from-indigo-600 to-fuchsia-600 hover:from-indigo-500 hover:to-fuchsia-500 text-white font-bold text-[11px] flex items-center justify-center gap-1.5 disabled:opacity-40"
              >
                <Play className="w-3.5 h-3.5" /> Ejecutar Pipeline Combinado ({selectedSkills.length})
              </button>
            </div>

            <div className="space-y-1.5">
              {skills.map((sk) => (
                <div
                  key={sk.id}
                  className="bg-slate-900/80 border border-slate-800 hover:border-slate-700 rounded-lg p-2.5 space-y-1.5"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="font-semibold text-slate-100 text-[11px]">{sk.name}</p>
                      <p className="text-[10px] font-mono text-indigo-300">{sk.id} · v{sk.version}</p>
                    </div>
                    <button
                      disabled={!!busyAction}
                      onClick={async () => {
                        const res = await onRunSkill(sk.id)
                        if (res?.ok) {
                          setLastOutput(`${sk.name}: ${res.summary || 'OK'}`)
                          loadCatalogs()
                        }
                      }}
                      className="px-2.5 py-1 rounded bg-indigo-600 hover:bg-indigo-500 text-white text-[10px] font-semibold shrink-0 disabled:opacity-40"
                    >
                      Ejecutar
                    </button>
                  </div>
                  <p className="text-[10px] text-slate-400 leading-snug">{sk.description}</p>
                  <div className="flex flex-wrap gap-1">
                    {sk.capabilities.slice(0, 4).map((cap) => (
                      <span
                        key={cap}
                        className="px-1.5 py-0.5 rounded bg-slate-950 border border-slate-800 text-[9px] text-slate-400"
                      >
                        {cap}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </>
        )}

        {/* TAB 3: EDITABLE TEMPLATES & SELF-IMPROVEMENT TELEMETRY */}
        {subTab === 'templates' && (
          <>
            <div className="flex items-center justify-between gap-2">
              <select
                value={tplCategory}
                onChange={(e) => setTplCategory(e.target.value)}
                className="flex-1 bg-slate-950 border border-slate-700 rounded px-2 py-1 text-[11px] text-slate-200"
              >
                <option value="all">Todas las plantillas ({templates.length})</option>
                {categories.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
              <button
                onClick={loadCatalogs}
                title="Actualizar catálogo y telemetría"
                className="p-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300"
              >
                <RefreshCw className="w-3.5 h-3.5" />
              </button>
            </div>

            <div className="space-y-1.5">
              {filteredTemplates.map((tpl) => (
                <div
                  key={tpl.id}
                  className="bg-slate-900/80 border border-slate-800 rounded-lg p-2 flex items-start justify-between gap-2"
                >
                  <div className="min-w-0">
                    <p className="font-semibold text-slate-100 text-[11px] truncate">{tpl.name}</p>
                    <p className="text-[10px] text-fuchsia-300 font-mono">{tpl.category}</p>
                    <p className="text-[10px] text-slate-400 line-clamp-2 mt-0.5">{tpl.description}</p>
                  </div>
                  <button
                    disabled={!!busyAction}
                    onClick={async () => {
                      const res = await onApplyTemplate(tpl.id, {
                        target_clip_id: selectedClipId,
                        timeline_start: Number(playhead.toFixed(2)),
                      })
                      if (res?.ok) setLastOutput(`Plantilla '${tpl.name}' aplicada`)
                    }}
                    className="px-2 py-1 rounded bg-fuchsia-600/80 hover:bg-fuchsia-500 text-white text-[10px] font-semibold shrink-0 disabled:opacity-40"
                  >
                    Aplicar
                  </button>
                </div>
              ))}
            </div>

            {/* Autonomous Self-Improvement & Telemetry Card */}
            {telemetry && (
              <div className="bg-slate-900/90 border border-emerald-500/30 rounded-lg p-2.5 space-y-2">
                <p className="text-[11px] font-semibold text-emerald-300 flex items-center gap-1.5">
                  <Activity className="w-3.5 h-3.5" /> Telemetría y Auto-Mejora
                </p>
                <div className="grid grid-cols-3 gap-1.5 text-center">
                  <div className="bg-slate-950 rounded p-1.5 border border-slate-800">
                    <p className="text-[9px] text-slate-400">Acciones</p>
                    <p className="text-xs font-bold text-slate-100">{telemetry.total_actions_recorded}</p>
                  </div>
                  <div className="bg-slate-950 rounded p-1.5 border border-slate-800">
                    <p className="text-[9px] text-slate-400">Skills</p>
                    <p className="text-xs font-bold text-indigo-300">{telemetry.skill_runs}</p>
                  </div>
                  <div className="bg-slate-950 rounded p-1.5 border border-slate-800">
                    <p className="text-[9px] text-slate-400">Render</p>
                    <p className="text-xs font-bold text-emerald-300">
                      {telemetry.render_stats.avg_realtime_speed != null
                        ? `${telemetry.render_stats.avg_realtime_speed}x`
                        : '—'}
                    </p>
                  </div>
                </div>

                {telemetry.saved_macros.length > 0 && (
                  <div className="space-y-1">
                    <p className="text-[10px] text-slate-400 font-semibold">Macros guardadas:</p>
                    {telemetry.saved_macros.map((m) => (
                      <div key={m.id} className="flex items-center justify-between bg-slate-950 px-2 py-1 rounded border border-slate-800">
                        <span className="text-[10px] text-slate-200 truncate">{m.name}</span>
                        <button
                          onClick={() => onRunMacro(m.id)}
                          className="text-[10px] text-emerald-300 hover:underline font-semibold"
                        >
                          Ejecutar
                        </button>
                      </div>
                    ))}
                  </div>
                )}

                {telemetry.suggestions.length > 0 && (
                  <div className="space-y-1">
                    {telemetry.suggestions.slice(0, 3).map((s, idx) => (
                      <div key={idx} className="bg-emerald-950/30 border border-emerald-500/25 rounded p-1.5">
                        <p className="text-[10px] font-semibold text-emerald-200">{s.title}</p>
                        <p className="text-[9px] text-slate-400">{s.recommendation}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </>
        )}

        {lastOutput && (
          <div className="p-2 rounded bg-slate-950 border border-fuchsia-500/35 text-[10px] text-fuchsia-200">
            {lastOutput}
          </div>
        )}
      </div>
    </div>
  )
}
