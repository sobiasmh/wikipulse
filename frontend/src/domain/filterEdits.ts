import type { Edit } from './models'

export interface FeedFilter {
  wiki: string // empty means all wikis
  hideBots: boolean
}

export function filterEdits(edits: Edit[], { wiki, hideBots }: FeedFilter): Edit[] {
  return edits.filter((edit) => (!wiki || edit.wiki === wiki) && !(hideBots && edit.isBot))
}
