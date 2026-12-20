import { expect, it } from 'vitest'
import { splitComment } from './splitComment'

it.each([
  ['/* Overview */ Clarified wording', 'Overview', 'Clarified wording'],
  ['/* wbsetclaim-create:2||1 */ [[Property:P50]]', 'wbsetclaim-create', '[[Property:P50]]'],
  ['/* History */', 'History', ''],
  ['Minor copyedit', null, 'Minor copyedit'],
  ['Fixed /* this */ later', null, 'Fixed /* this */ later'], // only at the start
  ['/* never closed', null, '/* never closed'],
  ['/**/ text', null, 'text'],
  ['', null, ''],
])('splits "%s"', (comment, section, text) => {
  expect(splitComment(comment)).toEqual({ section, text })
})
