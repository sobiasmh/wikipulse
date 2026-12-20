import { expect, it } from 'vitest'
import type { Flag, Verdict } from './models'
import { orderFlags } from './orderFlags'

const flag = (id: string, verdict: Verdict, isActive = true) =>
  ({ edit: { id }, verdict, isActive }) as Flag

const orderedIds = (flags: Flag[]) => orderFlags(flags).map((item) => item.edit.id)

it('puts edits that are probably fine last and keeps the order otherwise', () => {
  const flags = [
    flag('fine 1', 'probablyFine'),
    flag('waiting', 'waiting'),
    flag('fine 2', 'probablyFine'),
    flag('suspicious', 'suspicious'),
    flag('not checked', 'notChecked'),
  ]
  expect(orderedIds(flags)).toEqual(['waiting', 'suspicious', 'not checked', 'fine 1', 'fine 2'])
})

it('leaves out flags the AI has cleared', () => {
  expect(orderedIds([flag('cleared', 'probablyFine', false), flag('kept', 'waiting')])).toEqual([
    'kept',
  ])
})
