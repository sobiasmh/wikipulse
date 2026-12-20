import type { ConnectionState, StreamStatus } from './models'

export interface StatusDescription {
  text: string
  level: 'good' | 'waiting' | 'problem'
}

/**
 * Two links can fail: this page to the backend, and the backend to its source of edits.
 * Turn both into one message. Our own link comes first, because without it we know nothing else.
 */
export function describeStatus(
  connection: ConnectionState,
  stream: StreamStatus | null,
): StatusDescription {
  if (connection === 'reconnecting') {
    return { text: 'Server connection lost. Reconnecting…', level: 'problem' }
  }
  if (connection === 'connecting' || stream === null) {
    return { text: 'Connecting…', level: 'waiting' }
  }
  if (stream.mode === 'replay') {
    return stream.connected
      ? { text: 'Replaying a recording', level: 'good' }
      : { text: 'Recording ended. Restarting…', level: 'waiting' }
  }
  return stream.connected
    ? { text: 'Live', level: 'good' }
    : { text: 'Wikipedia stream unavailable. Waiting for it to return…', level: 'problem' }
}
