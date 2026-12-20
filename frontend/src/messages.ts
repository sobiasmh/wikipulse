// The messages the backend sends over the WebSocket. They match backend/app/pipeline.py.

export interface Edit {
  id: string
  type: 'edit' | 'new'
  wiki: string
  title: string
  user: string
  comment: string
  bot: boolean
  timestamp: number // seconds since 1970
  size_change: number | null // bytes; null means unknown
  url: string | null
}

export interface PageCount {
  wiki: string
  title: string
  edits: number
}

export interface StatsMessage {
  type: 'stats'
  edits_per_minute: number
  top_pages: PageCount[]
}

export interface StatusMessage {
  type: 'status'
  mode: 'live' | 'replay'
  connected: boolean // is the backend connected to its source?
}

export interface EditsMessage {
  type: 'edits'
  edits: Edit[] // oldest first
}

export interface SnapshotMessage {
  type: 'snapshot'
  edits: Edit[] // oldest first
  stats: StatsMessage
  status: StatusMessage
}

export type PulseMessage = SnapshotMessage | EditsMessage | StatsMessage | StatusMessage

/** Read one message, or return null if it is broken or of a type we do not know. */
export function parseMessage(text: string): PulseMessage | null {
  let value: unknown
  try {
    value = JSON.parse(text)
  } catch {
    return null
  }
  return isPulseMessage(value) ? value : null
}

// Checks the parts that would crash the page if they were missing. The fields inside
// each edit are trusted, because our own backend has already cleaned them.
function isPulseMessage(value: unknown): value is PulseMessage {
  if (!isObject(value)) return false
  switch (value.type) {
    case 'snapshot':
      return Array.isArray(value.edits) && isStats(value.stats) && isStatus(value.status)
    case 'edits':
      return Array.isArray(value.edits)
    case 'stats':
      return isStats(value)
    case 'status':
      return isStatus(value)
    default:
      return false
  }
}

function isStats(value: unknown): value is StatsMessage {
  return (
    isObject(value) && typeof value.edits_per_minute === 'number' && Array.isArray(value.top_pages)
  )
}

function isStatus(value: unknown): value is StatusMessage {
  return isObject(value) && typeof value.connected === 'boolean'
}

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}
