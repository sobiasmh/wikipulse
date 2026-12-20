import { describe, expect, it } from 'vitest'
import type { Edit, Flag, PulseUpdate, Summary } from './models'
import { applyUpdate, emptyState, MAX_EDITS, MAX_FLAGS, MAX_TREND } from './pulseState'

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

function makeFlag(id: string, changes: Partial<Flag> = {}): Flag {
  return {
    edit: makeEdits(id)[0],
    ruleReasons: ['Left the page empty'],
    isStrong: false,
    verdict: 'waiting',
    aiReason: null,
    isActive: true,
    ...changes,
  }
}

const summary: Summary = { text: 'Busy.', dataTime: null, isAvailable: true, isSample: false }

const snapshot: PulseUpdate = {
  type: 'snapshot',
  edits: makeEdits('a', 'b'),
  stats: { editsPerMinute: 2, topPages: [], topArticles: [], isWarmingUp: false },
  status: { mode: 'live', connected: true },
  summary,
  flags: [makeFlag('a'), makeFlag('b')],
}

const ids = (edits: Edit[]) => edits.map((edit) => edit.id)
const flagIds = (flags: Flag[]) => flags.map((flag) => flag.edit.id)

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

  it('collects each wiki once, in alphabetical order', () => {
    const from = (wiki: string): Edit => ({ ...makeEdits('x')[0], wiki })
    const before = applyUpdate(emptyState, { type: 'edits', edits: [from('frwiki'), from('dewiki')] })
    expect(before.wikis).toEqual(['dewiki', 'frwiki'])
    const after = applyUpdate(before, { type: 'edits', edits: [from('dewiki'), from('enwiki')] })
    expect(after.wikis).toEqual(['dewiki', 'enwiki', 'frwiki'])
  })

  it('keeps only the latest edits', () => {
    const many = makeEdits(...Array.from({ length: MAX_EDITS + 50 }, (_, n) => String(n)))
    const state = applyUpdate(emptyState, { type: 'edits', edits: many })
    expect(state.edits).toHaveLength(MAX_EDITS)
    expect(state.edits[0].id).toBe(String(MAX_EDITS + 49))
  })

  it('records the trend, but not while warming up, and starts again on a snapshot', () => {
    const add = (state: typeof emptyState, editsPerMinute: number, isWarmingUp = false) =>
      applyUpdate(state, { type: 'stats', stats: { editsPerMinute, topPages: [], topArticles: [], isWarmingUp } })

    let state = add(add(add(emptyState, 1, true), 10), 20)
    expect(state.trend).toEqual([10, 20])
    for (let n = 0; n < MAX_TREND; n++) state = add(state, n)
    expect(state.trend).toHaveLength(MAX_TREND)
    expect(applyUpdate(state, snapshot).trend).toEqual([2])
  })

  it('shows new flags first, and updates a flag in place when the AI has answered', () => {
    let state = applyUpdate(emptyState, snapshot)
    expect(flagIds(state.flags)).toEqual(['b', 'a'])
    state = applyUpdate(state, { type: 'flag', flag: makeFlag('c') })
    state = applyUpdate(state, {
      type: 'flag',
      flag: makeFlag('b', { verdict: 'probablyFine', isActive: false }),
    })
    expect(flagIds(state.flags)).toEqual(['c', 'b', 'a'])
    expect(state.flags[1].isActive).toBe(false)
  })

  it('keeps only the latest flags', () => {
    let state = emptyState
    for (let n = 0; n <= MAX_FLAGS; n++) {
      state = applyUpdate(state, { type: 'flag', flag: makeFlag(String(n)) })
    }
    expect(state.flags).toHaveLength(MAX_FLAGS)
    expect(state.flags[0].edit.id).toBe(String(MAX_FLAGS))
  })

  it('replaces the summary', () => {
    const next = { ...summary, text: 'Quiet.' }
    const state = applyUpdate(applyUpdate(emptyState, snapshot), { type: 'summary', summary: next })
    expect(state.summary).toEqual(next)
  })

  it('updates stats and status without touching the edits', () => {
    const before = applyUpdate(emptyState, snapshot)
    const after = applyUpdate(
      applyUpdate(before, { type: 'stats', stats: { editsPerMinute: 9, topPages: [], topArticles: [], isWarmingUp: false } }),
      { type: 'status', status: { mode: 'live', connected: false } },
    )
    expect(after.stats?.editsPerMinute).toBe(9)
    expect(after.status?.connected).toBe(false)
    expect(after.edits).toBe(before.edits)
  })
})
