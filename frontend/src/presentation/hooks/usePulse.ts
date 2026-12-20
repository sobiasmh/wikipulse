import { useEffect, useReducer, useState } from 'react'
import { PulseConnection } from '../../data/PulseConnection'
import type { ConnectionState } from '../../domain/models'
import { applyUpdate, emptyState, type PulseState } from '../../domain/pulseState'

const WS_URL: string = import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws'

/** Live dashboard data, plus the state of our connection to the backend. */
export function usePulse(): PulseState & { connection: ConnectionState } {
  const [state, dispatch] = useReducer(applyUpdate, emptyState)
  const [connection, setConnection] = useState<ConnectionState>('connecting')

  useEffect(() => {
    const pulse = new PulseConnection(WS_URL, {
      onUpdate: dispatch,
      onStateChange: setConnection,
    })
    pulse.start()
    return () => pulse.stop() // runs when the page closes, and between StrictMode's two mounts
  }, [])

  return { ...state, connection }
}
