import { expect, it } from 'vitest'
import { formatDuration, formatSizeChange } from './format'

it('shows the direction of a size change, and does not confuse unknown with 0', () => {
  expect(formatSizeChange(120)).toBe('+120 bytes')
  expect(formatSizeChange(-45)).toMatch(/^[-−]45 bytes$/)
  expect(formatSizeChange(0)).toBe('0 bytes')
  expect(formatSizeChange(null)).toBe('size unknown')
})

it('describes how much time the trend covers', () => {
  expect([2, 59, 60, 119, 120, 300].map(formatDuration)).toEqual([
    '2 seconds',
    '59 seconds',
    'minute',
    'minute',
    '2 minutes',
    '5 minutes',
  ])
})
