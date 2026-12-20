import type { Edit, PulseMessage, StatsMessage, StatusMessage } from './messages'

export const MAX_EDITS = 200

export interface PulseState {
  edits: Edit[] // newest first
  stats: StatsMessage | null // null until the first message arrives
  status: StatusMessage | null
}

export const emptyState: PulseState = { edits: [], stats: null, status: null }

/** Work out the new dashboard data after a message. Never changes the old data. */
export function applyMessage(state: PulseState, message: PulseMessage): PulseState {
  switch (message.type) {
    case 'snapshot':
      // Replace everything, so nothing is shown twice after reconnecting.
      return {
        edits: newestFirst(message.edits),
        stats: message.stats,
        status: message.status,
      }
    case 'edits':
      return { ...state, edits: newestFirst(message.edits, state.edits) }
    case 'stats':
      return { ...state, stats: message }
    case 'status':
      return { ...state, status: message }
  }
}

function newestFirst(arrived: Edit[], older: Edit[] = []): Edit[] {
  return [...arrived.toReversed(), ...older].slice(0, MAX_EDITS)
}
