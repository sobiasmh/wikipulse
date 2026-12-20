import type { Edit, PulseStats, PulseUpdate, StreamStatus } from './models'

// More than the feed shows, so filtering for a small wiki still finds something.
export const MAX_EDITS = 2000

export interface PulseState {
  edits: Edit[] // newest first
  stats: PulseStats | null // null until the first update arrives
  status: StreamStatus | null
}

export const emptyState: PulseState = { edits: [], stats: null, status: null }

/** Work out the new dashboard data after an update. Never changes the old data. */
export function applyUpdate(state: PulseState, update: PulseUpdate): PulseState {
  switch (update.type) {
    case 'snapshot':
      // Replace everything, so nothing is shown twice after reconnecting.
      return {
        edits: newestFirst(update.edits),
        stats: update.stats,
        status: update.status,
      }
    case 'edits':
      return { ...state, edits: newestFirst(update.edits, state.edits) }
    case 'stats':
      return { ...state, stats: update.stats }
    case 'status':
      return { ...state, status: update.status }
  }
}

function newestFirst(arrived: Edit[], older: Edit[] = []): Edit[] {
  return [...arrived.toReversed(), ...older].slice(0, MAX_EDITS)
}
