import { useState } from 'react'
import type { FeedFilter } from '../../domain/filterEdits'

/** Remembers what the user chose to see in the feed. */
export function useFeedFilter() {
  const [filter, setFilter] = useState<FeedFilter>({ wiki: '', hideBots: false })
  return {
    filter,
    setWiki: (wiki: string) => setFilter((old) => ({ ...old, wiki })),
    setHideBots: (hideBots: boolean) => setFilter((old) => ({ ...old, hideBots })),
  }
}
