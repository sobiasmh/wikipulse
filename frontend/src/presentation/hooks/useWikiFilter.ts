import { useState } from 'react'
import { filterEdits, listWikis } from '../../domain/filterEdits'
import type { Edit } from '../../domain/models'

/** Remembers the chosen wiki and applies it to the edits. */
export function useWikiFilter(edits: Edit[]) {
  const [wiki, setWiki] = useState('')
  return { wiki, setWiki, wikis: listWikis(edits), filtered: filterEdits(edits, wiki) }
}
