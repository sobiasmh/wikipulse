import { describe, expect, it } from 'vitest'
import { filterEdits, listWikis } from './filterEdits'
import type { Edit } from './models'

const edits = ['enwiki', 'dewiki', 'enwiki', 'commonswiki'].map(
  (wiki, n) => ({ id: String(n), wiki }) as Edit,
)
const ids = (wiki: string) => filterEdits(edits, wiki).map((edit) => edit.id)

describe('filterEdits', () => {
  it.each(['en', 'enwiki', ' ENWIKI '])('finds enwiki from "%s"', (text) => {
    expect(ids(text)).toEqual(['0', '2'])
  })

  it.each(['', '   '])('keeps everything when the text is "%s"', (text) => {
    expect(ids(text)).toHaveLength(4)
  })

  it('finds nothing for an unknown wiki', () => {
    expect(ids('klingon')).toEqual([])
  })
})

it('lists each wiki once, in alphabetical order', () => {
  expect(listWikis(edits)).toEqual(['commonswiki', 'dewiki', 'enwiki'])
})
