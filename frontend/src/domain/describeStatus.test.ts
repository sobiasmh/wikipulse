import { expect, it } from 'vitest'
import { describeStatus } from './describeStatus'
import type { StreamStatus } from './models'

const live: StreamStatus = { mode: 'live', connected: true }
const liveLost: StreamStatus = { mode: 'live', connected: false }
const replay: StreamStatus = { mode: 'replay', connected: true }
const replayEnded: StreamStatus = { mode: 'replay', connected: false }

it.each([
  ['connecting', null, 'Connecting…'],
  ['open', null, 'Connecting…'], // connected, but nothing has arrived yet
  ['open', live, 'Live'],
  ['open', replay, 'Replaying a recording'],
  ['open', replayEnded, 'Recording ended. Restarting…'],
  ['open', liveLost, 'Wikipedia stream unavailable. Waiting for it to return…'],
  // The last known stream status is out of date once our own connection is lost.
  ['reconnecting', live, 'Server connection lost. Reconnecting…'],
] as const)('%s with stream %o shows "%s"', (connection, stream, text) => {
  expect(describeStatus(connection, stream).text).toBe(text)
})
