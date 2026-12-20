// The messages exactly as the backend sends them, in snake_case.
// They match pipeline.py, summary.py and review.py in backend/app. Only the data layer uses these types.

export interface EditDto {
  id: string
  type: 'edit' | 'new'
  wiki: string
  title: string
  user: string
  comment: string
  bot: boolean
  timestamp: number // seconds since 1970
  size_change: number | null
  url: string | null
}

export interface PageCountDto {
  wiki: string
  title: string
  edits: number
}

export interface StatsDto {
  type: 'stats'
  edits_per_minute: number
  top_pages: PageCountDto[]
  top_articles: PageCountDto[]
  warming_up: boolean
}

export interface StatusDto {
  type: 'status'
  mode: 'live' | 'replay'
  connected: boolean
}

export interface SummaryDto {
  type: 'summary'
  text: string | null
  data_time: number | null // seconds since 1970
  available: boolean
  provider: string
}

export interface FlagDto {
  edit: EditDto
  rule_reasons: string[]
  strong: boolean
  verdict: 'waiting' | 'suspicious' | 'probably_fine' | 'not_checked'
  ai_reason: string | null
  active: boolean
}

export interface FlagMessageDto {
  type: 'flag'
  flag: FlagDto
}

export interface EditsDto {
  type: 'edits'
  edits: EditDto[]
}

export interface SnapshotDto {
  type: 'snapshot'
  edits: EditDto[]
  stats: StatsDto
  status: StatusDto
  summary: SummaryDto
  flags: FlagDto[]
}

export type MessageDto =
  | SnapshotDto
  | EditsDto
  | StatsDto
  | StatusDto
  | SummaryDto
  | FlagMessageDto
