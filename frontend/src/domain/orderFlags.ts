import type { Flag } from './models'

/**
 * The flags to show. Ones the AI thinks are fine go last, in the same order otherwise.
 * Those are always strong signs, because the AI clears weak ones completely.
 */
export function orderFlags(flags: Flag[]): Flag[] {
  const active = flags.filter((flag) => flag.isActive)
  return [
    ...active.filter((flag) => flag.verdict !== 'probablyFine'),
    ...active.filter((flag) => flag.verdict === 'probablyFine'),
  ]
}
