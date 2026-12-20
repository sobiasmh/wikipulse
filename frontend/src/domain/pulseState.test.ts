import { describe, expect, it } from 'vitest'
import type { Edit, PulseUpdate } from './models'
import { applyUpdate, emptyState, MAX_EDITS, MAX_TREND } from './pulseState'

function makeEdits(...ids: string[]): Edit[] {
  return ids.map((id) => ({
    id,
    type: 'edit',
    wiki: 'enwiki',
    title: 'Mars',
    user: 'ExampleEditor',
    comment: '',
    isBot: false,
    happenedAt: new Date(0),
    sizeChange: 0,
    url: null,
  }))
}

const snapshot: PulseUpdate = {
  type: 'snapshot',
  edits: makeEdits('a', 'b'),
  stats: { editsPerMinute: 2, topPages: [], isWarmingUp: false },
  status: { mode: 'live', connected: true },
}

const ids = (edits: Edit[]) => edits.map((edit) => edit.id)

describe('applyUpdate', () => {
  it('shows new edits first', () => {
    const before = applyUpdate(emptyState, snapshot)
    const after = applyUpdate(before, { type: 'edits', edits: makeEdits('c', 'd') })
    expect(ids(after.edits)).toEqual(['d', 'c', 'b', 'a'])
    expect(ids(before.edits)).toEqual(['b', 'a']) // the old data is not changed
  })

  it('replaces everything on a snapshot, so reconnecting shows no duplicates', () => {
    const state = applyUpdate(applyUpdate(emptyState, snapshot), snapshot)
    expect(ids(state.edits)).toEqual(['b', 'a'])
  })

  it('keeps only the latest edits', () => {
    const many = makeEdits(...Array.from({ length: MAX_EDITS + 50 }, (_, n) => String(n)))
    const state = applyUpdate(emptyState, { type: 'edits', edits: many })
    expect(state.edits).toHaveLength(MAX_EDITS)
    expect(state.edits[0].id).toBe(String(MAX_EDITS + 49))
  })

  it('records the trend, but not while warming up, and starts again on a snapshot', () => {
    const add = (state: typeof emptyState, editsPerMinute: number, isWarmingUp = false) =>
      applyUpdate(state, { type: 'stats', stats: { editsPerMinute, topPages: [], isWarmingUp } })

    let state = add(add(add(emptyState, 1, true), 10), 20)
    expect(state.trend).toEqual([10, 20])
    for (let n = 0; n < MAX_TREND; n++) state = add(state, n)
    expect(state.trend).toHaveLength(MAX_TREND)
    expect(applyUpdate(state, snapshot).trend).toEqual([2])
  })

  it('updates stats and status without touching the edits', () => {
    const before = applyUpdate(emptyState, snapshot)
    const after = applyUpdate(
      applyUpdate(before, { type: 'stats', stats: { editsPerMinute: 9, topPages: [], isWarmingUp: false } }),
      { type: 'status', status: { mode: 'live', connected: false } },
    )
    expect(after.stats?.editsPerMinute).toBe(9)
    expect(after.status?.connected).toBe(false)
    expect(after.edits).toBe(before.edits)
  })
})
