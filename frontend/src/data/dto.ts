// The messages exactly as the backend sends them, in snake_case.
// They match backend/app/pipeline.py. Only the data layer uses these types.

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
  warming_up: boolean
}

export interface StatusDto {
  type: 'status'
  mode: 'live' | 'replay'
  connected: boolean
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
}

export type MessageDto = SnapshotDto | EditsDto | StatsDto | StatusDto
