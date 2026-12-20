import { expect, it } from 'vitest'
import { filterEdits } from './filterEdits'
import type { Edit } from './models'

const edits = [
  { id: 'a', wiki: 'enwiki', isBot: false },
  { id: 'b', wiki: 'enwiki', isBot: true },
  { id: 'c', wiki: 'simplewiki', isBot: false },
] as Edit[]

it.each([
  ['', false, ['a', 'b', 'c']],
  ['', true, ['a', 'c']],
  ['enwiki', false, ['a', 'b']],
  ['enwiki', true, ['a']],
  ['frwiki', false, []],
])('with wiki "%s" and hideBots %s keeps %j', (wiki, hideBots, expected) => {
  expect(filterEdits(edits, { wiki, hideBots }).map((edit) => edit.id)).toEqual(expected)
})
