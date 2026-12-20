// What the app is about. Nothing here knows about React, the network or the backend's format.

export interface Edit {
  id: string
  type: 'edit' | 'new'
  wiki: string
  title: string
  user: string
  comment: string
  isBot: boolean
  happenedAt: Date
  sizeChange: number | null // bytes; null means unknown
  url: string | null
}

export interface PageCount {
  wiki: string
  title: string
  edits: number
}

export interface PulseStats {
  editsPerMinute: number
  topPages: PageCount[]
  isWarmingUp: boolean // less than a minute of data, so editsPerMinute is too low
}

/** The backend's link to its source of edits. */
export interface StreamStatus {
  mode: 'live' | 'replay'
  connected: boolean
}

/** This page's link to the backend. */
export type ConnectionState = 'connecting' | 'open' | 'reconnecting'

/** Something new to show. Edits are oldest first, in the order they arrived. */
export type PulseUpdate =
  | { type: 'snapshot'; edits: Edit[]; stats: PulseStats; status: StreamStatus }
  | { type: 'edits'; edits: Edit[] }
  | { type: 'stats'; stats: PulseStats }
  | { type: 'status'; status: StreamStatus }
