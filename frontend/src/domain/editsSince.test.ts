import { expect, it } from 'vitest'
import { editsSince } from './editsSince'
import type { Edit } from './models'

const list = (...ids: string[]) => ids.map((id) => ({ id }) as Edit)

it('finds the edits above the newest one on screen', () => {
  expect(editsSince(list('b', 'a'), list('d', 'c', 'b', 'a'))).toEqual(list('d', 'c'))
})

it('finds nothing when the screen is up to date', () => {
  expect(editsSince(list('b', 'a'), list('b', 'a'))).toEqual([])
})

it('counts everything when the screen was empty', () => {
  expect(editsSince([], list('b', 'a'))).toEqual(list('b', 'a'))
})

it('says it does not know when the edit on screen has been forgotten', () => {
  expect(editsSince(list('a'), list('d', 'c'))).toBeNull()
})
