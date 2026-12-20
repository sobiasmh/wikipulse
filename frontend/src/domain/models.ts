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
  topArticles: PageCount[] // only Wikipedia articles
  isWarmingUp: boolean // less than a minute of data, so editsPerMinute is too low
}

/** The AI's short description of what is busy now. */
export interface Summary {
  text: string | null // null until the first one is ready
  dataTime: Date | null // when the numbers in the text were true
  isAvailable: boolean // false if the AI did not answer last time; the text is then an old one
  isSample: boolean // prepared text, because the backend has no AI key
}

export type Verdict = 'waiting' | 'suspicious' | 'probablyFine' | 'notChecked'

/** An edit that the backend's rules picked out, with the AI's opinion if there is one. */
export interface Flag {
  edit: Edit
  ruleReasons: string[]
  isStrong: boolean
  verdict: Verdict
  aiReason: string | null
  isActive: boolean // false once the AI has cleared it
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
  | {
      type: 'snapshot'
      edits: Edit[]
      stats: PulseStats
      status: StreamStatus
      summary: Summary
      flags: Flag[]
    }
  | { type: 'edits'; edits: Edit[] }
  | { type: 'stats'; stats: PulseStats }
  | { type: 'status'; status: StreamStatus }
  | { type: 'summary'; summary: Summary }
  | { type: 'flag'; flag: Flag }
