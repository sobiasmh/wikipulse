import { expect, it } from 'vitest'
import { splitComment } from './splitComment'

it.each([
  ['/* Overview */ Clarified wording', 'Overview', 'Clarified wording'],
  ['/* wbsetclaim-create:2||1 */ [[Property:P50]]', null, 'Property:P50'],
  ['/* undo:0||5|Ana */ wrong date', null, 'wrong date'],
  ['/* Season 2: finale */ typo', 'Season 2: finale', 'typo'],
  ['Undid [[Special:Diff/12|12]] by [[User:Ana]]', null, 'Undid 12 by User:Ana'],
  ['added [[:Category:Birds]]', null, 'added Category:Birds'],
  ['[[Page|]] and [[cut off', null, 'Page and [[cut off'],
  ['/* History */', 'History', ''],
  ['Minor copyedit', null, 'Minor copyedit'],
  ['Fixed /* this */ later', null, 'Fixed /* this */ later'], // only at the start
  ['/* never closed', null, '/* never closed'],
  ['/**/ text', null, 'text'],
  ['', null, ''],
])('splits "%s"', (comment, section, text) => {
  expect(splitComment(comment)).toEqual({ section, text })
})
