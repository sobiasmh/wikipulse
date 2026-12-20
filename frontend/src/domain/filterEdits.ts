import type { Edit } from './models'

/** Keep the edits whose wiki contains the text, so "en" finds "enwiki". No text keeps all. */
export function filterEdits(edits: Edit[], wiki: string): Edit[] {
  const wanted = wiki.trim().toLowerCase()
  return wanted ? edits.filter((edit) => edit.wiki.toLowerCase().includes(wanted)) : edits
}

/** The different wikis in these edits, in alphabetical order. */
export function listWikis(edits: Edit[]): string[] {
  return [...new Set(edits.map((edit) => edit.wiki))].sort()
}
