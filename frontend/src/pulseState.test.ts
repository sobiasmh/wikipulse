import { describe, expect, it } from 'vitest'
import type { Edit, SnapshotMessage } from './messages'
import { applyMessage, emptyState, MAX_EDITS } from './pulseState'

function makeEdits(...ids: string[]): Edit[] {
  return ids.map((id) => ({
    id,
    type: 'edit',
    wiki: 'enwiki',
    title: 'Mars',
    user: 'ExampleEditor',
    comment: '',
    bot: false,
    timestamp: 1000,
    size_change: 0,
    url: null,
  }))
}

const snapshot: SnapshotMessage = {
  type: 'snapshot',
  edits: makeEdits('a', 'b'),
  stats: { type: 'stats', edits_per_minute: 2, top_pages: [] },
  status: { type: 'status', mode: 'live', connected: true },
}

const ids = (edits: Edit[]) => edits.map((edit) => edit.id)

describe('applyMessage', () => {
  it('shows new edits first', () => {
    const before = applyMessage(emptyState, snapshot)
    const after = applyMessage(before, { type: 'edits', edits: makeEdits('c', 'd') })
    expect(ids(after.edits)).toEqual(['d', 'c', 'b', 'a'])
    expect(ids(before.edits)).toEqual(['b', 'a']) // the old data is not changed
  })

  it('replaces everything on a snapshot, so reconnecting shows no duplicates', () => {
    const state = applyMessage(applyMessage(emptyState, snapshot), snapshot)
    expect(ids(state.edits)).toEqual(['b', 'a'])
  })

  it('keeps only the latest edits', () => {
    const many = makeEdits(...Array.from({ length: MAX_EDITS + 50 }, (_, n) => String(n)))
    const state = applyMessage(emptyState, { type: 'edits', edits: many })
    expect(state.edits).toHaveLength(MAX_EDITS)
    expect(state.edits[0].id).toBe(String(MAX_EDITS + 49))
  })

  it('updates stats and status without touching the edits', () => {
    const before = applyMessage(emptyState, snapshot)
    const after = applyMessage(
      applyMessage(before, { type: 'stats', edits_per_minute: 9, top_pages: [] }),
      { type: 'status', mode: 'live', connected: false },
    )
    expect(after.stats?.edits_per_minute).toBe(9)
    expect(after.status?.connected).toBe(false)
    expect(after.edits).toBe(before.edits)
  })
})
