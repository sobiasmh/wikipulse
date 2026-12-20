import { expect, it } from 'vitest'
import { describeVerdict } from './describeVerdict'
import type { Flag, Verdict } from './models'

const describeWith = (verdict: Verdict, aiReason: string | null = null) =>
  describeVerdict({ verdict, aiReason } as Flag)

it.each<[Verdict, string | null, string]>([
  ['waiting', null, 'Waiting for the AI’s opinion…'],
  ['suspicious', 'Rude comment.', 'AI opinion: suspicious. Rude comment.'],
  ['suspicious', null, 'AI opinion: suspicious.'],
  ['probablyFine', 'A revert.', 'AI opinion: probably fine. A revert.'],
  ['notChecked', null, 'Not checked by the AI.'],
])('describes %s with reason %s', (verdict, reason, expected) => {
  expect(describeWith(verdict, reason)).toBe(expected)
})
