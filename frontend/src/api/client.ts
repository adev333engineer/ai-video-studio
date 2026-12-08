import type {
  ExportJob,
  ExportProfile,
  HardwareInfo,
  MotionCatalogItem,
  Project,
  Recommendation,
  SfxCatalogItem,
  SkillInfo,
  StudioTemplate,
  TelemetryReport,
} from '../types/studio'

async function req<T = any>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: init?.body instanceof FormData ? undefined : { 'Content-Type': 'application/json' },
    ...init,
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(data.detail || data.error || `HTTP ${res.status}`)
  }
  return data as T
}

export const api = {
  getHardware: () => req<HardwareInfo>('/api/hardware'),
  getProject: () => req<Project>('/api/project'),
  listProjects: () => req<{ ok: boolean; projects: any[] }>('/api/projects'),
  newProject: (body: { name: string; width: number; height: number; fps: number; target_platform: string }) =>
    req('/api/projects/new', { method: 'POST', body: JSON.stringify(body) }),
  saveProject: () => req('/api/projects/save', { method: 'POST' }),
  loadProject: (project_id: string) =>
    req('/api/projects/load', { method: 'POST', body: JSON.stringify({ project_id }) }),
  recoverProject: (project_id: string) => req(`/api/projects/${project_id}/recover`, { method: 'POST' }),
  exportOtio: () => req('/api/projects/export-otio', { method: 'POST' }),
  updateSettings: (patch: Record<string, any>) =>
    req('/api/project/settings', { method: 'PATCH', body: JSON.stringify(patch) }),

  uploadMedia: async (file: File, addToTimeline = false) => {
    const fd = new FormData()
    fd.append('file', file)
    return req(`/api/media/upload?add_to_timeline=${addToTimeline}`, { method: 'POST', body: fd })
  },
  importMediaPath: (path: string, add_to_timeline = false) =>
    req('/api/media/import', { method: 'POST', body: JSON.stringify({ path, add_to_timeline }) }),
  importFolder: (folder_path: string, auto_analyze = true) =>
    req('/api/media/import-folder', { method: 'POST', body: JSON.stringify({ folder_path, auto_analyze }) }),
  deleteAsset: (assetId: string) => req(`/api/media/${assetId}?remove_clips=true`, { method: 'DELETE' }),
  createStoryboard: (target: string, num_frames = 9) =>
    req('/api/media/storyboard', { method: 'POST', body: JSON.stringify({ target, num_frames }) }),

  undo: () => req('/api/timeline/undo', { method: 'POST' }),
  redo: () => req('/api/timeline/redo', { method: 'POST' }),
  validateTimeline: () => req('/api/timeline/validate'),

  addTrack: (name: string, track_type: string) =>
    req('/api/tracks', { method: 'POST', body: JSON.stringify({ name, track_type }) }),
  updateTrack: (trackId: string, patch: Record<string, any>) =>
    req(`/api/tracks/${trackId}`, { method: 'PATCH', body: JSON.stringify(patch) }),

  addClip: (body: Record<string, any>) => req('/api/clips', { method: 'POST', body: JSON.stringify(body) }),
  updateClip: (clipId: string, patch: Record<string, any>) =>
    req(`/api/clips/${clipId}`, { method: 'PATCH', body: JSON.stringify(patch) }),
  deleteClip: (clipId: string, ripple = false) =>
    req(`/api/clips/${clipId}?ripple=${ripple}`, { method: 'DELETE' }),
  splitClip: (clipId: string, split_at_timeline: number) =>
    req(`/api/clips/${clipId}/split`, { method: 'POST', body: JSON.stringify({ split_at_timeline }) }),
  cutClip: (clipId: string, cut_start: number, cut_end: number, ripple = true) =>
    req(`/api/clips/${clipId}/cut`, { method: 'POST', body: JSON.stringify({ cut_start, cut_end, ripple }) }),
  trimClip: (clipId: string, source_start?: number, source_end?: number, ripple = false) =>
    req(`/api/clips/${clipId}/trim`, { method: 'POST', body: JSON.stringify({ source_start, source_end, ripple }) }),
  duplicateClip: (clipId: string) => req(`/api/clips/${clipId}/duplicate`, { method: 'POST' }),
  addEffect: (clipId: string, effect_type: string, intensity = 0.5) =>
    req(`/api/clips/${clipId}/effects`, { method: 'POST', body: JSON.stringify({ effect_type, intensity }) }),
  autoReframeClip: (clipId: string) => req(`/api/clips/${clipId}/auto-reframe`, { method: 'POST' }),

  addTextOverlay: (body: Record<string, any>) =>
    req('/api/overlays/text', { method: 'POST', body: JSON.stringify(body) }),
  addIntroOutro: (body: Record<string, any>) =>
    req('/api/overlays/intro-outro', { method: 'POST', body: JSON.stringify(body) }),
  addBackgroundMusic: (body: Record<string, any>) =>
    req('/api/audio/background-music', { method: 'POST', body: JSON.stringify(body) }),

  setSubtitles: (cues: any[], preset?: string, replace = true) =>
    req('/api/subtitles', { method: 'PUT', body: JSON.stringify({ cues, preset, replace }) }),
  updateSubtitleStyle: (patch: Record<string, any>) =>
    req('/api/subtitles/style', { method: 'PATCH', body: JSON.stringify(patch) }),
  updateSubtitleCue: (cueId: string, patch: Record<string, any>) =>
    req(`/api/subtitles/${cueId}`, { method: 'PATCH', body: JSON.stringify(patch) }),
  deleteSubtitleCue: (cueId: string) => req(`/api/subtitles/${cueId}`, { method: 'DELETE' }),
  exportSubtitles: (format: 'srt' | 'vtt' | 'ass') =>
    req(`/api/subtitles/export?format=${format}`, { method: 'POST' }),

  removeSilences: (noise_db = -35, min_duration = 0.6) =>
    req('/api/ai/remove-silences', { method: 'POST', body: JSON.stringify({ noise_db, min_duration }) }),
  generateSubtitles: (body: { asset_id?: string | null; language?: string | null; model_size?: string; preset?: string }) =>
    req('/api/ai/subtitles', { method: 'POST', body: JSON.stringify(body) }),
  analyzeAsset: (assetId: string) => req(`/api/ai/analyze/${assetId}`, { method: 'POST' }),
  analyzeAll: () => req('/api/ai/analyze-all', { method: 'POST' }),
  generateHighlights: (asset_id?: string | null, clip_duration = 10, max_highlights = 4) =>
    req('/api/ai/highlights', { method: 'POST', body: JSON.stringify({ asset_id, clip_duration, max_highlights }) }),
  getRecommendations: () => req<{ ok: boolean; recommendations: Recommendation[] }>('/api/ai/recommendations'),
  createVerticalClip: (body: Record<string, any>) =>
    req('/api/ai/vertical-clip', { method: 'POST', body: JSON.stringify(body) }),
  executeInstruction: (instruction: string, dry_run = false) =>
    req('/api/ai/instruct', { method: 'POST', body: JSON.stringify({ instruction, dry_run }) }),

  // Skills Ecosystem, Motion Graphics, SFX, Templates & Telemetry
  listSkills: () => req<{ ok: boolean; skills: SkillInfo[] }>('/api/skills'),
  runSkill: (skillId: string, params: Record<string, any> = {}) =>
    req(`/api/skills/${skillId}/run`, { method: 'POST', body: JSON.stringify(params) }),
  orchestrateSkills: (body: { goal: string; skill_ids?: string[]; params_by_skill?: Record<string, any> }) =>
    req('/api/skills/orchestrate', { method: 'POST', body: JSON.stringify(body) }),
  getMotionCatalog: () =>
    req<{ ok: boolean; motion_graphics: MotionCatalogItem[]; sfx: SfxCatalogItem[] }>('/api/motion/catalog'),
  createMotionGraphic: (body: Record<string, any>) =>
    req('/api/motion/create', { method: 'POST', body: JSON.stringify(body) }),
  addImpactMoment: (body: Record<string, any>) =>
    req('/api/motion/impact', { method: 'POST', body: JSON.stringify(body) }),
  addSfx: (body: Record<string, any>) => req('/api/motion/sfx', { method: 'POST', body: JSON.stringify(body) }),
  detectBeats: (body: { asset_id?: string | null; sensitivity?: number } = {}) =>
    req('/api/ai/beats', { method: 'POST', body: JSON.stringify(body) }),
  listTemplates: (category?: string) =>
    req<{ ok: boolean; templates: StudioTemplate[] }>(
      category ? `/api/templates?category=${encodeURIComponent(category)}` : '/api/templates',
    ),
  applyTemplate: (templateId: string, body: Record<string, any> = {}) =>
    req(`/api/templates/${templateId}/apply`, { method: 'POST', body: JSON.stringify(body) }),
  getTelemetryReport: () => req<TelemetryReport>('/api/telemetry/report'),
  runMacro: (macroId: string) => req(`/api/telemetry/macros/${macroId}/run`, { method: 'POST' }),

  listProfiles: () => req<{ ok: boolean; profiles: ExportProfile[] }>('/api/profiles'),
  saveCustomProfile: (profile: Partial<ExportProfile>) =>
    req('/api/profiles', { method: 'POST', body: JSON.stringify(profile) }),
  deleteCustomProfile: (profileId: string) => req(`/api/profiles/${profileId}`, { method: 'DELETE' }),
  exportAsync: (body: Record<string, any>) =>
    req<{ ok: boolean; job: ExportJob }>('/api/export/async', { method: 'POST', body: JSON.stringify(body) }),
  listJobs: () => req<{ ok: boolean; jobs: ExportJob[] }>('/api/jobs'),
}
