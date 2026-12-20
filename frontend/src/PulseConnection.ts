import { parseMessage, type PulseMessage } from './messages'

export type ConnectionState = 'connecting' | 'open' | 'reconnecting'

const FIRST_RETRY_MS = 1000
const MAX_RETRY_MS = 30_000

interface Handlers {
  onMessage: (message: PulseMessage) => void
  onStateChange: (state: ConnectionState) => void
}

/** Keeps one WebSocket open to the backend, and reconnects whenever it is lost. */
export class PulseConnection {
  private readonly url: string
  private readonly handlers: Handlers
  private socket: WebSocket | null = null
  private retryTimer: ReturnType<typeof setTimeout> | undefined
  private failures = 0

  constructor(url: string, handlers: Handlers) {
    this.url = url
    this.handlers = handlers
  }

  start(): void {
    const socket = new WebSocket(this.url)
    this.socket = socket
    socket.onopen = () => this.handlers.onStateChange('open')
    socket.onmessage = (event) => {
      this.failures = 0 // only a working connection resets the wait
      const message = parseMessage(event.data)
      if (message) this.handlers.onMessage(message)
      else console.warn('Ignored a message the dashboard does not understand')
    }
    // The browser also calls this when a connection could not be opened at all.
    socket.onclose = () => this.retryLater()
  }

  stop(): void {
    clearTimeout(this.retryTimer)
    if (this.socket) {
      // Remove the handlers first, so closing does not start a reconnect.
      this.socket.onopen = this.socket.onmessage = this.socket.onclose = null
      this.socket.close()
      this.socket = null
    }
  }

  private retryLater(): void {
    this.handlers.onStateChange('reconnecting')
    // Double the wait each time, with randomness so browsers do not all return at once.
    const longest = Math.min(FIRST_RETRY_MS * 2 ** this.failures, MAX_RETRY_MS)
    this.failures += 1
    this.retryTimer = setTimeout(() => this.start(), longest * (0.5 + Math.random() / 2))
  }
}
