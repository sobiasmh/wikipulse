import { useEffect, useReducer, useState } from 'react'
import { type ConnectionState, PulseConnection } from './PulseConnection'
import { applyMessage, emptyState, type PulseState } from './pulseState'

const WS_URL: string = import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws'

/** Live dashboard data, plus the state of our connection to the backend. */
export function usePulse(): PulseState & { connection: ConnectionState } {
  const [state, dispatch] = useReducer(applyMessage, emptyState)
  const [connection, setConnection] = useState<ConnectionState>('connecting')

  useEffect(() => {
    const pulse = new PulseConnection(WS_URL, {
      onMessage: dispatch,
      onStateChange: setConnection,
    })
    pulse.start()
    return () => pulse.stop() // runs when the page closes, and between StrictMode's two mounts
  }, [])

  return { ...state, connection }
}
