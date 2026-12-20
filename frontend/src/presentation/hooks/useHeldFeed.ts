import { useState } from 'react'
import type { Edit } from '../../domain/models'

/** Keeps the feed still while the user has paused it or scrolled down to read. */
export function useHeldFeed(latest: Edit[]) {
  const [isPaused, setIsPaused] = useState(false)
  const [isScrolled, setIsScrolled] = useState(false)
  const [held, setHeld] = useState<Edit[] | null>(null) // null while the feed is moving

  function update(paused: boolean, scrolled: boolean) {
    setIsPaused(paused)
    setIsScrolled(scrolled)
    // Already held? Then keep the same edits on screen.
    setHeld((old) => (paused || scrolled ? (old ?? latest) : null))
  }

  return {
    shown: held ?? latest,
    isHeld: held !== null,
    isPaused,
    togglePause: () => update(!isPaused, isScrolled),
    setScrolled: (scrolled: boolean) => {
      if (scrolled !== isScrolled) update(isPaused, scrolled)
    },
    resume: () => update(false, false),
  }
}
