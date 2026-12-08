export interface ColorGrade {
  brightness: number
  contrast: number
  saturation: number
  gamma: number
  hue: number
  temperature: number
  preset:
    | 'none'
    | 'cinematic'
    | 'vibrant'
    | 'warm'
    | 'cool'
    | 'bw'
    | 'vintage'
    | 'gaming_hdr'
    | 'cinematic_teal_orange'
    | 'noir_contrast'
    | 'golden_hour'
    | 'cyberpunk_neon'
    | 'vintage_35mm'
}

export interface TransformSettings {
  scale: number
  x: number
  y: number
  rotation: number
  opacity: number
  flip_h: boolean
  flip_v: boolean
}

export interface CropSettings {
  enabled: boolean
  x: number
  y: number
  width: number
  height: number
}

export interface AnimationSettings {
  type:
    | 'none'
    | 'zoom_in'
    | 'zoom_out'
    | 'pan_left'
    | 'pan_right'
    | 'pan_up'
    | 'pan_down'
    | 'ken_burns'
    | 'punch_in'
    | 'smart_reframe'
  intensity: number
  keyframes: Array<{ time: number; center_x: number; center_y: number }>
}

export interface VisualEffect {
  id: string
  type: string
  intensity: number
  params: Record<string, unknown>
}

export interface TransitionSpec {
  type: string
  duration: number
}

export interface AudioClipSettings {
  volume: number
  muted: boolean
  fade_in: number
  fade_out: number
  denoise: boolean
  denoise_strength: number
  normalize: boolean
  target_lufs: number
  sync_offset: number
  duck_under_speech: boolean
  duck_amount_db: number
}

export interface TextOverlaySpec {
  text: string
  subtitle_text: string
  style: 'title' | 'lower_third' | 'callout' | 'badge' | 'intro_card' | 'outro_card' | 'watermark'
  font_size: number
  color: string
  accent_color: string
  bg_color: string
  bg_opacity: number
  position: string
  x: number
  y: number
  fade_in: number
  fade_out: number
}

export interface MotionGraphicSpec {
  graphic_type: string
  title: string
  subtitle: string
  primary_color: string
  accent_color: string
  bg_color: string
  font_size: number
  position: string
  x: number
  y: number
  intensity: number
  particles: boolean
  seed: number
  params: Record<string, any>
  rendered_path?: string | null
  rendered_size?: [number, number] | null
  preview_frame_path?: string | null
}

export interface SubtitleWord {
  word: string
  start: number
  end: number
  probability: number
}

export interface SubtitleCue {
  id: string
  start: number
  end: number
  text: string
  words: SubtitleWord[]
}

export interface SubtitleStyle {
  preset:
    | 'tiktok_bold'
    | 'karaoke_highlight'
    | 'youtube_clean'
    | 'instagram_modern'
    | 'cinematic_minimal'
    | 'hormozi_pop'
    | 'gaming_neon'
    | 'mrbeast_impact'
    | 'iman_clean'
    | 'custom'
  font_name: string
  font_size: number
  primary_color: string
  highlight_color: string
  outline_color: string
  back_color: string
  outline_width: number
  shadow: number
  alignment: number
  margin_v: number
  uppercase: boolean
  max_words_per_line: number
  burn_in: boolean
  keyword_emphasis?: boolean
  emphasis_color?: string
  bounce_animation?: boolean
}

export interface MediaAsset {
  id: string
  name: string
  path: string
  media_type: 'video' | 'audio' | 'image'
  category: string
  duration: number
  width: number
  height: number
  fps: number
  has_audio: boolean
  audio_channels: number
  sample_rate: number
  bitrate: number
  file_size: number
  codec_video: string
  codec_audio: string
  thumbnail_path?: string | null
  waveform_peaks: number[]
  tags: string[]
  analysis: Record<string, any>
}

export interface Clip {
  id: string
  asset_id: string | null
  track_id: string
  name: string
  clip_type: 'video' | 'audio' | 'image' | 'text' | 'intro' | 'outro' | 'motion_graphic'
  timeline_start: number
  timeline_end: number
  duration: number
  source_start: number
  source_end: number
  speed: number
  transform: TransformSettings
  crop: CropSettings
  color_grade: ColorGrade
  effects: VisualEffect[]
  animation: AnimationSettings
  transition_in: TransitionSpec
  transition_out: TransitionSpec
  audio: AudioClipSettings
  text_overlay: TextOverlaySpec | null
  motion_graphic?: MotionGraphicSpec | null
  locked: boolean
  enabled: boolean
  notes: string
}

export interface Track {
  id: string
  name: string
  track_type: 'video' | 'overlay' | 'audio' | 'subtitle'
  index: number
  volume: number
  muted: boolean
  solo: boolean
  locked: boolean
  visible: boolean
  clips: Clip[]
}

export interface TimelineMarker {
  id: string
  time: number
  end_time?: number | null
  label: string
  marker_type: 'scene' | 'highlight' | 'chapter' | 'silence' | 'note'
  score: number
  color: string
  metadata: Record<string, any>
}

export interface OperationLogEntry {
  id: string
  timestamp: string
  source: string
  action: string
  params: Record<string, any>
  status: 'ok' | 'error' | 'warning'
  message: string
}

export interface ProjectSettings {
  width: number
  height: number
  fps: number
  sample_rate: number
  background_color: string
  target_platform: 'youtube' | 'tiktok' | 'instagram' | 'custom'
  reframe_mode: 'fit' | 'fill' | 'smart_reframe' | 'blur_bg' | 'gameplay_split'
  auto_duck_music: boolean
  master_normalize: boolean
  master_target_lufs: number
}

export interface Project {
  id: string
  name: string
  created_at: string
  updated_at: string
  settings: ProjectSettings
  assets: Record<string, MediaAsset>
  tracks: Track[]
  subtitles: SubtitleCue[]
  subtitle_style: SubtitleStyle
  markers: TimelineMarker[]
  operation_log: OperationLogEntry[]
  total_duration: number
  history?: { undo_count: number; redo_count: number }
}

export interface ExportProfile {
  id: string
  name: string
  platform: 'youtube' | 'tiktok' | 'instagram' | 'custom'
  width: number
  height: number
  fps: number
  video_codec: string
  audio_codec: string
  video_bitrate: string | null
  audio_bitrate: string
  crf: number
  preset: string
  container: 'mp4' | 'mov' | 'mkv' | 'webm'
  aspect_ratio: string
  target_lufs: number
  burn_subtitles: boolean
  subtitle_preset: string
  reframe_mode: string
  use_hw_accel: boolean
  description: string
  custom: boolean
}

export interface ExportJob {
  id: string
  job_type: string
  label: string
  status: 'queued' | 'running' | 'completed' | 'failed'
  progress: number
  message: string
  created_at: string
  result?: any
  error?: string | null
}

export interface HardwareInfo {
  ffmpeg_path: string
  ffprobe_path: string
  nvenc_h264: boolean
  nvenc_hevc: boolean
  cuda_whisper_available: boolean
  cpu_count: number
}

export interface Recommendation {
  id: string
  priority: 'high' | 'medium' | 'low'
  category: string
  title: string
  description: string
  action: string
  params: Record<string, any>
}

export interface SkillInfo {
  id: string
  name: string
  category: string
  version: string
  description: string
  adapted_from: string[]
  capabilities: string[]
  default_params: Record<string, any>
}

export interface MotionCatalogItem {
  type: string
  category: string
  name: string
  description: string
  default_duration: number
}

export interface SfxCatalogItem {
  type: string
  description: string
  default_duration: number
}

export interface StudioTemplate {
  id: string
  name: string
  category: string
  description: string
  editable_params: Record<string, any>
  builtin?: boolean
}

export interface TelemetryReport {
  ok: boolean
  total_actions_recorded: number
  top_actions: Array<[string, number]>
  frequent_sequences: Array<{ sequence: string[]; count: number }>
  render_stats: {
    total_renders: number
    avg_realtime_speed: number | null
    cpu_fallbacks: number
  }
  skill_runs: number
  recurring_errors: Record<string, number>
  saved_macros: Array<{ id: string; name: string; description: string; steps: any[] }>
  suggestions: Array<{ type: string; priority: string; title: string; recommendation: string }>
}
