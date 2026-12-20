import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { PulseConnection } from './PulseConnection'

/** Stands in for the browser's WebSocket, so tests decide what happens. */
class FakeSocket {
  static all: FakeSocket[] = []
  onopen: (() => void) | null = null
  onmessage: ((event: { data: string }) => void) | null = null
  onclose: (() => void) | null = null
  closed = false

  constructor() {
    FakeSocket.all.push(this)
  }

  close() {
    this.closed = true
    this.onclose?.()
  }
}

const latest = () => FakeSocket.all[FakeSocket.all.length - 1]

function connect() {
  const handlers = { onMessage: vi.fn(), onStateChange: vi.fn() }
  const connection = new PulseConnection('ws://test', handlers)
  connection.start()
  return { connection, ...handlers }
}

beforeEach(() => {
  FakeSocket.all = []
  vi.useFakeTimers()
  vi.stubGlobal('WebSocket', FakeSocket)
  vi.spyOn(Math, 'random').mockReturnValue(1) // always the longest wait
  vi.spyOn(console, 'warn').mockImplementation(() => {})
})

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('PulseConnection', () => {
  it('passes on good messages and survives broken ones', () => {
    const { onMessage } = connect()
    latest().onmessage?.({ data: 'not json' })
    latest().onmessage?.({ data: '{"type":"edits","edits":[]}' })
    expect(onMessage).toHaveBeenCalledExactlyOnceWith({ type: 'edits', edits: [] })
  })

  it('reconnects after the connection is lost', () => {
    const { onStateChange } = connect()
    latest().onopen?.()
    latest().onclose?.()
    expect(onStateChange.mock.calls).toEqual([['open'], ['reconnecting']])

    vi.advanceTimersByTime(1000)
    expect(FakeSocket.all).toHaveLength(2)
  })

  it('waits longer after each failure, up to a limit', () => {
    connect()
    for (const wait of [1000, 2000, 4000, 8000, 16_000, 30_000, 30_000]) {
      const before = FakeSocket.all.length
      latest().onclose?.()
      vi.advanceTimersByTime(wait - 1)
      expect(FakeSocket.all).toHaveLength(before)
      vi.advanceTimersByTime(1)
      expect(FakeSocket.all).toHaveLength(before + 1)
    }
  })

  it('goes back to a short wait once messages arrive', () => {
    connect()
    latest().onclose?.()
    vi.advanceTimersByTime(1000)
    latest().onmessage?.({ data: '{"type":"edits","edits":[]}' })
    latest().onclose?.()
    vi.advanceTimersByTime(1000)
    expect(FakeSocket.all).toHaveLength(3)
  })

  it('closes the socket and does not reconnect when stopped', () => {
    const { connection } = connect()
    connection.stop()
    vi.advanceTimersByTime(60_000)
    expect(latest().closed).toBe(true)
    expect(FakeSocket.all).toHaveLength(1)
  })

  it('cancels a planned reconnect when stopped', () => {
    const { connection } = connect()
    latest().onclose?.()
    connection.stop()
    vi.advanceTimersByTime(60_000)
    expect(FakeSocket.all).toHaveLength(1)
  })
})
