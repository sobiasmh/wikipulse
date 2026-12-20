import { useState } from 'react'

/** Shows the latest value, or the value from when the user pressed pause. */
export function usePause<T>(latest: T) {
  const [frozen, setFrozen] = useState<{ value: T } | null>(null)
  const isPaused = frozen !== null
  return {
    shown: isPaused ? frozen.value : latest,
    isPaused,
    togglePause: () => setFrozen(isPaused ? null : { value: latest }),
  }
}
