import { describe, expect, it } from 'vitest'
import { parseUpdate } from './mappers'

const editDto = {
  id: 'abc-123',
  type: 'edit',
  wiki: 'enwiki',
  title: 'Mars',
  user: 'ExampleEditor',
  comment: 'Minor copyedit',
  bot: true,
  timestamp: 1794996000,
  size_change: -20,
  url: 'https://en.wikipedia.org/wiki/Mars',
}
const edit = {
  id: 'abc-123',
  type: 'edit',
  wiki: 'enwiki',
  title: 'Mars',
  user: 'ExampleEditor',
  comment: 'Minor copyedit',
  isBot: true,
  happenedAt: new Date('2026-11-18T10:00:00Z'),
  sizeChange: -20,
  url: 'https://en.wikipedia.org/wiki/Mars',
}
const page = { wiki: 'enwiki', title: 'Mars', edits: 3 }
const article = { wiki: 'frwiki', title: 'Vénus', edits: 2 }
const statsDto = {
  type: 'stats',
  edits_per_minute: 5,
  top_pages: [page],
  top_articles: [article],
  warming_up: true,
}
const stats = {
  editsPerMinute: 5,
  topPages: [page],
  topArticles: [article],
  isWarmingUp: true,
}
const statusDto = { type: 'status', mode: 'live', connected: true }
const status = { mode: 'live', connected: true }

const summaryDto = {
  type: 'summary',
  text: 'Busy.',
  data_time: 1794996000,
  available: true,
  provider: 'gemini',
}
const summary = {
  text: 'Busy.',
  dataTime: new Date('2026-11-18T10:00:00Z'),
  isAvailable: true,
  isSample: false,
}
const flagDto = {
  edit: editDto,
  rule_reasons: ['Left the page empty'],
  strong: true,
  verdict: 'probably_fine',
  ai_reason: 'Looks like a clean-up.',
  active: true,
}
const flag = {
  edit,
  ruleReasons: ['Left the page empty'],
  isStrong: true,
  verdict: 'probablyFine',
  aiReason: 'Looks like a clean-up.',
  isActive: true,
}

const parse = (message: unknown) => parseUpdate(JSON.stringify(message))

describe('parseUpdate', () => {
  it('converts edits to camelCase, with a real date', () => {
    expect(parse({ type: 'edits', edits: [editDto] })).toEqual({ type: 'edits', edits: [edit] })
  })

  it('keeps an unknown size as null, not 0', () => {
    const update = parse({ type: 'edits', edits: [{ ...editDto, size_change: null }] })
    expect(update).toMatchObject({ edits: [{ sizeChange: null }] })
  })

  it('converts stats', () => {
    expect(parse(statsDto)).toEqual({ type: 'stats', stats })
  })

  it('converts status', () => {
    expect(parse(statusDto)).toEqual({ type: 'status', status })
  })

  it('converts a snapshot', () => {
    const dto = {
      type: 'snapshot',
      edits: [editDto],
      stats: statsDto,
      status: statusDto,
      summary: summaryDto,
      flags: [flagDto],
    }
    expect(parse(dto)).toEqual({
      type: 'snapshot',
      edits: [edit],
      stats,
      status,
      summary,
      flags: [flag],
    })
  })

  it('converts a summary', () => {
    expect(parse(summaryDto)).toEqual({ type: 'summary', summary })
  })

  it('converts a summary that is not ready, from the fake AI', () => {
    const dto = { ...summaryDto, text: null, data_time: null, provider: 'fake' }
    expect(parse(dto)).toMatchObject({ summary: { text: null, dataTime: null, isSample: true } })
  })

  it('converts a flag', () => {
    expect(parse({ type: 'flag', flag: flagDto })).toEqual({ type: 'flag', flag })
  })

  it.each([
    'not json',
    'null',
    '5',
    '{}',
    '{"type":"surprise"}',
    '{"type":"edits"}',
    '{"type":"edits","edits":[null]}',
    '{"type":"stats","edits_per_minute":"5","top_pages":[],"top_articles":[]}',
    '{"type":"stats","edits_per_minute":5,"top_pages":[]}',
    '{"type":"snapshot","edits":[]}',
    '{"type":"summary"}',
    '{"type":"flag","flag":{}}',
  ])('ignores %s', (text) => {
    expect(parseUpdate(text)).toBeNull()
  })
})
