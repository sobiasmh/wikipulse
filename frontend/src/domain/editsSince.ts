import type { Edit } from './models'

/**
 * The edits that arrived after the newest one on screen. Both lists are newest first.
 * Returns null if we cannot tell, because that edit has already been forgotten.
 */
export function editsSince(shown: Edit[], latest: Edit[]): Edit[] | null {
  if (shown.length === 0) return latest
  const position = latest.findIndex((edit) => edit.id === shown[0].id)
  return position === -1 ? null : latest.slice(0, position)
}
