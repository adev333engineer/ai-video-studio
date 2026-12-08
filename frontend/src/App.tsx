import { useCallback, useEffect, useMemo, useState } from 'react'
import { Bot, Captions, Download, Film, Sliders, Sparkles, Volume2 } from 'lucide-react'
import { api } from './api/client'
import { AIConsolePanel } from './components/AIConsolePanel'
import { AudioMixerPanel } from './components/AudioMixerPanel'
import { ExportPanel } from './components/ExportPanel'
import { MediaBinPanel } from './components/MediaBinPanel'
import { PreviewMonitor } from './components/PreviewMonitor'
import { PropertiesInspector } from './components/PropertiesInspector'
import { SkillsMotionPanel } from './components/SkillsMotionPanel'
import { SubtitlesPanel } from './components/SubtitlesPanel'
import { TimelinePanel } from './components/TimelinePanel'
import { TopToolbar } from './components/TopToolbar'
import type { Clip, ExportJob, ExportProfile, HardwareInfo, Project, Recommendation, TimelineMarker } from './types/studio'

export default function App() {
  const [project, setProject] = useState<Project | null>(null)
  const [hardware, setHardware] = useState<HardwareInfo | null>(null)
  const [profiles, setProfiles] = useState<ExportProfile[]>([])
  const [jobs, setJobs] = useState<ExportJob[]>([])
  const [recommendations, setRecommendations] = useState<Recommendation[]>([])
  const [wsConnected, setWsConnected] = useState(false)

  const [leftTab, setLeftTab] = useState<'media' | 'subtitles' | 'audio'>('media')
  const [rightTab, setRightTab] = useState<'inspector' | 'studio' | 'ai' | 'export'>('studio')
  const [selectedClipId, setSelectedClipId] = useState<string | null>(null)
  const [playhead, setPlayhead] = useState(0)
  const [isPlaying, setIsPlaying] = useState(false)
  const [busyAction, setBusyAction] = useState<string | null>(null)
  const [toast, setToast] = useState<{ msg: string; kind: 'ok' | 'err' } | null>(null)

  const notify = useCallback((msg: string, kind: 'ok' | 'err' = 'ok') => {
    setToast({ msg, kind })
    setTimeout(() => setToast((cur) => (cur?.msg === msg ? null : cur)), 4200)
  }, [])

  const refreshAll = useCallback(async () => {
    const [proj, hw, profs, jbs, recs] = await Promise.all([
      api.getProject(),
      api.getHardware(),
      api.listProfiles(),
      api.listJobs(),
      api.getRecommendations(),
    ])
    setProject(proj)
    setHardware(hw)
    setProfiles(profs.profiles)
    setJobs(jbs.jobs)
    setRecommendations(recs.recommendations)
  }, [])

  // Initial load + WebSocket live sync
  useEffect(() => {
    refreshAll().catch((e) => notify(`Error conectando con el servidor: ${e.message}`, 'err'))

    const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const ws = new WebSocket(`${proto}://${window.location.host}/ws`)
    ws.onopen = () => setWsConnected(true)
    ws.onclose = () => setWsConnected(false)
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data)
        if (msg.event === 'connected' || msg.event === 'project_updated') {
          if (msg.project) setProject(msg.project)
          if (msg.jobs) setJobs(msg.jobs)
        } else if (msg.event === 'job_updated' && msg.job) {
          setJobs((prev) => {
            const exists = prev.some((j) => j.id === msg.job.id)
            return exists ? prev.map((j) => (j.id === msg.job.id ? msg.job : j)) : [msg.job, ...prev]
          })
        }
      } catch {
        // ignore malformed frames
      }
    }
    return () => ws.close()
  }, [refreshAll, notify])

  // Playback timer
  useEffect(() => {
    if (!isPlaying || !project) return
    let last = performance.now()
    let raf = 0
    const tick = (now: number) => {
      const dt = (now - last) / 1000
      last = now
      setPlayhead((prev) => {
        const nxt = prev + dt
        if (project.total_duration > 0 && nxt >= project.total_duration) {
          setIsPlaying(false)
          return 0
        }
        return nxt
      })
      raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [isPlaying, project])

  // Global keyboard shortcuts
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes((e.target as HTMLElement)?.tagName)) return
      if (e.code === 'Space') {
        e.preventDefault()
        setIsPlaying((v) => !v)
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
        e.preventDefault()
        api.undo().then(() => api.getProject().then(setProject))
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y') {
        e.preventDefault()
        api.redo().then(() => api.getProject().then(setProject))
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  const run = async (label: string, fn: () => Promise<any>, successMsg?: string) => {
    setBusyAction(label)
    try {
      const res = await fn()
      const fresh = await api.getProject()
      setProject(fresh)
      if (successMsg) notify(successMsg, 'ok')
      return res
    } catch (err: any) {
      notify(err.message || 'Operación fallida', 'err')
    } finally {
      setBusyAction(null)
    }
  }

  const selectedClip: Clip | null = useMemo(() => {
    if (!project || !selectedClipId) return null
    for (const tr of project.tracks) {
      const found = tr.clips.find((c) => c.id === selectedClipId)
      if (found) return found
    }
    return null
  }, [project, selectedClipId])

  const highlightMarkers = useMemo(
    () => (project?.markers || []).filter((m) => m.marker_type === 'highlight'),
    [project],
  )

  if (!project) {
    return (
      <div className="h-screen w-screen bg-[#090d16] flex items-center justify-center text-slate-300 text-sm">
        Iniciando AI Video Studio...
      </div>
    )
  }

  return (
    <div className="h-screen w-screen flex flex-col bg-[#090d16] text-slate-100 overflow-hidden">
      {/* Top Toolbar */}
      <TopToolbar
        project={project}
        hardware={hardware}
        wsConnected={wsConnected}
        selectedClipId={selectedClipId}
        busyAction={busyAction}
        onNewProject={() =>
          run('Nuevo proyecto', () => api.newProject({ name: `Proyecto ${new Date().toLocaleTimeString()}`, width: 1920, height: 1080, fps: 30, target_platform: 'youtube' }), 'Nuevo proyecto creado')
        }
        onSaveProject={() => run('Guardando', () => api.saveProject(), 'Proyecto guardado + snapshot de recuperación')}
        onRecoverProject={() => run('Recuperando', () => api.recoverProject(project.id), 'Último autoguardado restaurado')}
        onUndo={() => run('Deshaciendo', () => api.undo())}
        onRedo={() => run('Rehaciendo', () => api.redo())}
        onSplitAtPlayhead={() => {
          if (selectedClipId) run('Dividiendo clip', () => api.splitClip(selectedClipId, playhead), 'Clip dividido en el cabezal')
        }}
        onRemoveSilences={() =>
          run('Eliminando silencios', () => api.removeSilences(-35, 0.6), 'Silencios detectados y recortados')
        }
        onAddTextOverlay={() =>
          run(
            'Añadiendo título',
            () => api.addTextOverlay({ text: 'TÍTULO DESTACADO', subtitle_text: 'AI Video Studio', timeline_start: playhead, duration: 3.5, style: 'lower_third', position: 'bottom_left' }),
            'Título añadido en la pista de Gráficos',
          )
        }
        onAddIntro={() =>
          run('Añadiendo intro', () => api.addIntroOutro({ kind: 'intro', title: project.name, subtitle: 'Producido con AI Video Studio', duration: 2.5 }), 'Tarjeta Intro añadida')
        }
        onAnalyzeAll={() =>
          run(
            'Analizando medios IA',
            async () => {
              const r = await api.analyzeAll()
              setRecommendations(r.recommendations || [])
              setRightTab('ai')
            },
            'Análisis IA completado (escenas, silencios y highlights)',
          )
        }
        onSwitchAspect={(preset) => {
          const map = {
            youtube: { width: 1920, height: 1080, target_platform: 'youtube', reframe_mode: 'fit' },
            tiktok: { width: 1080, height: 1920, target_platform: 'tiktok', reframe_mode: 'smart_reframe' },
            square: { width: 1080, height: 1080, target_platform: 'instagram', reframe_mode: 'fill' },
          }[preset]
          run('Cambiando formato', () => api.updateSettings(map), `Formato cambiado a ${preset.toUpperCase()}`)
        }}
        onOpenExport={() => setRightTab('export')}
      />

      {/* Middle 3-Column Studio Workspace */}
      <div className="flex-1 flex min-h-0 overflow-hidden">
        {/* Left Dock: Media Bin / Subtitles / Audio Mixer */}
        <aside className="w-76 shrink-0 bg-[#0d1322] border-r border-slate-800 flex flex-col">
          <div className="grid grid-cols-3 border-b border-slate-800 text-[11px] font-semibold">
            {[
              { id: 'media', label: 'Medios', icon: Film },
              { id: 'subtitles', label: 'Subtítulos', icon: Captions },
              { id: 'audio', label: 'Audio', icon: Volume2 },
            ].map((t) => {
              const Icon = t.icon
              return (
                <button
                  key={t.id}
                  onClick={() => setLeftTab(t.id as any)}
                  className={`py-2 flex items-center justify-center gap-1 border-b-2 transition ${
                    leftTab === t.id
                      ? 'border-indigo-500 text-white bg-slate-900/80'
                      : 'border-transparent text-slate-400 hover:text-slate-200'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" /> {t.label}
                </button>
              )
            })}
          </div>
          <div className="flex-1 min-h-0">
            {leftTab === 'media' && (
              <MediaBinPanel
                assets={Object.values(project.assets)}
                busyAction={busyAction}
                onUploadFiles={async (files) => {
                  await run(
                    'Importando archivos',
                    async () => {
                      for (const f of Array.from(files)) {
                        await api.uploadMedia(f, true)
                      }
                    },
                    `${files.length} archivo(s) importado(s)`,
                  )
                }}
                onImportFolder={(folder) =>
                  run('Importando carpeta', () => api.importFolder(folder, true), 'Carpeta importada y organizada con IA')
                }
                onAddToTimeline={(asset) =>
                  run('Añadiendo clip', () => api.addClip({ asset_id: asset.id }), `'${asset.name}' añadido al timeline`)
                }
                onAnalyzeAsset={(id) =>
                  run(
                    'Analizando clip',
                    async () => {
                      await api.analyzeAsset(id)
                      const r = await api.getRecommendations()
                      setRecommendations(r.recommendations)
                    },
                    'Análisis IA del clip completado',
                  )
                }
                onDeleteAsset={(id) => run('Eliminando medio', () => api.deleteAsset(id))}
              />
            )}
            {leftTab === 'subtitles' && (
              <SubtitlesPanel
                cues={project.subtitles}
                style={project.subtitle_style}
                playhead={playhead}
                busyAction={busyAction}
                onAutoTranscribe={(preset, language) =>
                  run('Transcribiendo audio (Whisper)', () => api.generateSubtitles({ preset, language }), 'Subtítulos generados y sincronizados')
                }
                onUpdateStyle={(patch) => run('Actualizando estilo', () => api.updateSubtitleStyle(patch))}
                onUpdateCue={(id, patch) => run('Editando subtítulo', () => api.updateSubtitleCue(id, patch))}
                onDeleteCue={(id) => run('Borrando subtítulo', () => api.deleteSubtitleCue(id))}
                onAddCue={(start, end, text) =>
                  run('Añadiendo subtítulo', () => api.setSubtitles([{ start, end, text }], undefined, false))
                }
                onExportSubtitles={(fmt) =>
                  run(`Exportando .${fmt}`, () => api.exportSubtitles(fmt), `Subtítulos exportados en formato .${fmt.toUpperCase()}`)
                }
                onSeek={setPlayhead}
              />
            )}
            {leftTab === 'audio' && (
              <AudioMixerPanel
                project={project}
                onUpdateTrack={(id, patch) => run('Actualizando pista', () => api.updateTrack(id, patch))}
                onUpdateSettings={(patch) => run('Actualizando audio', () => api.updateSettings(patch))}
                onAddBackgroundMusic={(assetId, volume, duck) =>
                  run(
                    'Añadiendo música',
                    () => api.addBackgroundMusic({ asset_id: assetId, volume, duck_under_speech: duck }),
                    'Música de fondo añadida con Auto-Ducking',
                  )
                }
                onEnhanceAllAudio={() =>
                  run('Mejorando audio', () => api.executeInstruction('mejora el audio con denoise y normalización'), 'Denoise y normalización aplicados')
                }
              />
            )}
          </div>
        </aside>

        {/* Center: Preview Monitor */}
        <main className="flex-1 min-w-0 flex flex-col">
          <PreviewMonitor
            project={project}
            playhead={playhead}
            isPlaying={isPlaying}
            onTogglePlay={() => setIsPlaying((v) => !v)}
            onSeek={setPlayhead}
          />
        </main>

        {/* Right Dock: Inspector / Skills & Motion / AI Console / Export */}
        <aside className="w-[356px] shrink-0 bg-[#0d1322] border-l border-slate-800 flex flex-col">
          <div className="grid grid-cols-4 border-b border-slate-800 text-[10px] font-semibold">
            {[
              { id: 'studio', label: 'Skills/MG', icon: Sparkles },
              { id: 'ai', label: 'Consola IA', icon: Bot },
              { id: 'inspector', label: 'Propiedades', icon: Sliders },
              { id: 'export', label: 'Exportar', icon: Download },
            ].map((t) => {
              const Icon = t.icon
              return (
                <button
                  key={t.id}
                  onClick={() => setRightTab(t.id as any)}
                  className={`py-2 px-1 flex items-center justify-center gap-1 border-b-2 transition ${
                    rightTab === t.id
                      ? 'border-indigo-500 text-white bg-slate-900/80'
                      : 'border-transparent text-slate-400 hover:text-slate-200'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5 shrink-0" />
                  <span className="truncate">{t.label}</span>
                </button>
              )
            })}
          </div>
          <div className="flex-1 min-h-0">
            {rightTab === 'studio' && (
              <SkillsMotionPanel
                playhead={playhead}
                selectedClipId={selectedClipId}
                busyAction={busyAction}
                onRunSkill={(skillId, params) =>
                  run(`Ejecutando skill ${skillId}`, () => api.runSkill(skillId, params), `Skill '${skillId}' completada`)
                }
                onOrchestrate={(goal, skillIds) =>
                  run(
                    'Orquestando skills IA',
                    () => api.orchestrateSkills({ goal, skill_ids: skillIds }),
                    'Orquestación multi-skill completada',
                  )
                }
                onCreateMotionGraphic={(payload) =>
                  run(
                    'Renderizando Motion Graphic',
                    () => api.createMotionGraphic(payload),
                    `Motion Graphic '${payload.graphic_type}' añadido con canal alfa`,
                  )
                }
                onAddImpactMoment={(payload) =>
                  run(
                    'Creando Impacto Sincronizado',
                    () => api.addImpactMoment(payload),
                    `Combo "${payload.text || 'PERFECT TIMING'}" añadido (MG + Shake + Flash + SFX)`,
                  )
                }
                onAddSfx={(payload) =>
                  run('Sintetizando SFX', () => api.addSfx(payload), `SFX '${payload.sfx_type}' añadido al timeline`)
                }
                onApplyTemplate={(templateId, payload) =>
                  run('Aplicando plantilla', () => api.applyTemplate(templateId, payload), `Plantilla '${templateId}' aplicada`)
                }
                onRunMacro={(macroId) =>
                  run('Ejecutando macro', () => api.runMacro(macroId), `Macro '${macroId}' ejecutada`)
                }
              />
            )}
            {rightTab === 'inspector' && (
              <PropertiesInspector
                clip={selectedClip}
                onUpdateClip={(id, patch) => run('Actualizando clip', () => api.updateClip(id, patch))}
                onAddEffect={(id, fx, intensity) => run('Aplicando efecto', () => api.addEffect(id, fx, intensity), `Efecto '${fx}' añadido`)}
                onAutoReframe={(id) =>
                  run('Calculando reencuadre 9:16', () => api.autoReframeClip(id), 'Keyframes de seguimiento inteligente 9:16 aplicados')
                }
              />
            )}
            {rightTab === 'ai' && (
              <AIConsolePanel
                recommendations={recommendations}
                highlights={highlightMarkers}
                logs={project.operation_log}
                busyAction={busyAction}
                onExecuteInstruction={(prompt) =>
                  run(
                    'Ejecutando orden IA',
                    async () => {
                      const res = await api.executeInstruction(prompt)
                      const recs = await api.getRecommendations()
                      setRecommendations(recs.recommendations)
                      return res
                    },
                    'Plan de edición IA completado',
                  )
                }
                onApplyRecommendation={(rec) =>
                  run(
                    `Aplicando: ${rec.title}`,
                    async () => {
                      if (rec.action === 'remove_silences') await api.removeSilences()
                      else if (rec.action === 'generate_subtitles') await api.generateSubtitles({ preset: rec.params.preset })
                      else if (rec.action === 'create_vertical_clip') await api.createVerticalClip(rec.params)
                      else if (rec.action === 'add_intro') await api.addIntroOutro({ kind: 'intro', ...rec.params })
                      else await api.executeInstruction(rec.title)
                      const recs = await api.getRecommendations()
                      setRecommendations(recs.recommendations)
                    },
                    `Recomendación aplicada: ${rec.title}`,
                  )
                }
                onCreateVerticalFromHighlight={(mk: TimelineMarker) =>
                  run(
                    'Generando Short 9:16',
                    () =>
                      api.createVerticalClip({
                        asset_id: mk.metadata?.asset_id || null,
                        start: mk.time,
                        end: mk.end_time || mk.time + 10,
                        profile_id: 'tiktok_vertical',
                      }),
                    'Short 9:16 exportado y verificado en exports/',
                  )
                }
                onRefreshRecommendations={async () => {
                  const r = await api.getRecommendations()
                  setRecommendations(r.recommendations)
                }}
                onSeek={setPlayhead}
              />
            )}
            {rightTab === 'export' && (
              <ExportPanel
                profiles={profiles}
                jobs={jobs}
                totalDuration={project.total_duration}
                onExportSingle={(payload) =>
                  run('Iniciando render', () => api.exportAsync(payload), 'Render enviado a la cola en segundo plano')
                }
                onExportBatch={(profileIds) =>
                  run('Iniciando exportación por lotes', () => api.exportAsync({ profile_ids: profileIds }), `Lote de ${profileIds.length} exportaciones iniciado`)
                }
                onSaveCustomProfile={async (profile) => {
                  await run('Guardando perfil', () => api.saveCustomProfile(profile), 'Perfil personalizado guardado')
                  const p = await api.listProfiles()
                  setProfiles(p.profiles)
                }}
              />
            )}
          </div>
        </aside>
      </div>

      {/* Bottom Multi-Track Timeline */}
      <TimelinePanel
        project={project}
        playhead={playhead}
        selectedClipId={selectedClipId}
        onSeek={setPlayhead}
        onSelectClip={(id) => {
          setSelectedClipId(id)
          if (id) setRightTab('inspector')
        }}
        onMoveClip={(id, start) => run('Moviendo clip', () => api.updateClip(id, { timeline_start: start }))}
        onSplitClip={(id) => run('Dividiendo clip', () => api.splitClip(id, playhead), 'Clip dividido')}
        onDuplicateClip={(id) => run('Duplicando clip', () => api.duplicateClip(id), 'Clip duplicado')}
        onDeleteClip={(id) => {
          setSelectedClipId(null)
          run('Eliminando clip', () => api.deleteClip(id, true), 'Clip eliminado')
        }}
        onUpdateTrack={(id, patch) => run('Actualizando pista', () => api.updateTrack(id, patch))}
        onAddTrack={(type) => run('Añadiendo pista', () => api.addTrack(`${type.toUpperCase()} Extra`, type))}
      />

      {/* Live Status / Toast Bar */}
      {(busyAction || toast) && (
        <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-1.5 items-end pointer-events-none">
          {busyAction && (
            <div className="px-3.5 py-2 rounded-lg bg-indigo-600 text-white text-xs font-semibold shadow-xl flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-white animate-ping" />
              {busyAction}...
            </div>
          )}
          {toast && (
            <div
              className={`px-3.5 py-2 rounded-lg text-xs font-semibold shadow-xl border ${
                toast.kind === 'ok'
                  ? 'bg-emerald-950/95 border-emerald-500/50 text-emerald-200'
                  : 'bg-rose-950/95 border-rose-500/50 text-rose-200'
              }`}
            >
              {toast.msg}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
