import { expect, it } from 'vitest'
import { formatSizeChange } from './format'

it('shows the direction of a size change, and does not confuse unknown with 0', () => {
  expect(formatSizeChange(120)).toBe('+120 bytes')
  expect(formatSizeChange(-45)).toMatch(/^[-−]45 bytes$/)
  expect(formatSizeChange(0)).toBe('0 bytes')
  expect(formatSizeChange(null)).toBe('size unknown')
})
