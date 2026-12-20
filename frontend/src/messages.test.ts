import { describe, expect, it } from 'vitest'
import { parseMessage } from './messages'

const stats = { type: 'stats', edits_per_minute: 5, top_pages: [] }
const status = { type: 'status', mode: 'live', connected: true }

describe('parseMessage', () => {
  it.each([
    stats,
    status,
    { type: 'edits', edits: [] },
    { type: 'snapshot', edits: [], stats, status },
  ])('accepts a good $type message', (message) => {
    expect(parseMessage(JSON.stringify(message))).toEqual(message)
  })

  it.each([
    'not json',
    'null',
    '5',
    '{}',
    '{"type":"surprise"}',
    '{"type":"edits"}',
    '{"type":"stats","edits_per_minute":"5","top_pages":[]}',
    '{"type":"snapshot","edits":[]}',
  ])('ignores %s', (text) => {
    expect(parseMessage(text)).toBeNull()
  })
})
