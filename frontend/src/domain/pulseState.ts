import type { Edit, Flag, PulseStats, PulseUpdate, StreamStatus, Summary } from './models'

// More than the feed shows, so filtering for a small wiki still finds something.
export const MAX_EDITS = 2000

// The backend sends stats once a second, so this is five minutes.
export const MAX_TREND = 300

export const MAX_FLAGS = 50

export interface PulseState {
  edits: Edit[] // newest first
  wikis: string[] // every wiki seen so far, in alphabetical order
  stats: PulseStats | null // null until the first update arrives
  status: StreamStatus | null
  trend: number[] // edits per minute, once a second, oldest first
  summary: Summary | null
  flags: Flag[] // newest first, including ones the AI has cleared
}

export const emptyState: PulseState = {
  edits: [],
  wikis: [],
  stats: null,
  status: null,
  trend: [],
  summary: null,
  flags: [],
}

/** Work out the new dashboard data after an update. Never changes the old data. */
export function applyUpdate(state: PulseState, update: PulseUpdate): PulseState {
  switch (update.type) {
    case 'snapshot':
      // Replace everything, so nothing is shown twice after reconnecting.
      return {
        edits: newestFirst(update.edits),
        wikis: addWikis(state.wikis, update.edits),
        stats: update.stats,
        status: update.status,
        trend: addToTrend([], update.stats),
        summary: update.summary,
        flags: update.flags.toReversed(),
      }
    case 'edits':
      return {
        ...state,
        edits: newestFirst(update.edits, state.edits),
        wikis: addWikis(state.wikis, update.edits),
      }
    case 'stats':
      return {
        ...state,
        stats: update.stats,
        trend: addToTrend(state.trend, update.stats),
      }
    case 'status':
      return { ...state, status: update.status }
    case 'summary':
      return { ...state, summary: update.summary }
    case 'flag':
      return { ...state, flags: addOrReplace(state.flags, update.flag) }
  }
}

// Warm-up numbers are too low, so they would draw a rise that never happened.
function addToTrend(trend: number[], stats: PulseStats): number[] {
  return stats.isWarmingUp ? trend : [...trend, stats.editsPerMinute].slice(-MAX_TREND)
}

// The list only grows, so the wiki menu does not change under someone who is using it.
function addWikis(wikis: string[], edits: Edit[]): string[] {
  const added = edits.map((edit) => edit.wiki).filter((wiki) => !wikis.includes(wiki))
  return added.length === 0 ? wikis : [...new Set([...wikis, ...added])].sort()
}

// The same flag arrives again when the AI has answered. It keeps its place in the list.
function addOrReplace(flags: Flag[], flag: Flag): Flag[] {
  const isSame = (other: Flag) => other.edit.id === flag.edit.id
  if (flags.some(isSame)) return flags.map((other) => (isSame(other) ? flag : other))
  return [flag, ...flags].slice(0, MAX_FLAGS)
}

function newestFirst(arrived: Edit[], older: Edit[] = []): Edit[] {
  return [...arrived.toReversed(), ...older].slice(0, MAX_EDITS)
}
