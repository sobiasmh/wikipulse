import { describeStatus } from '../../domain/describeStatus'
import type { ConnectionState, StreamStatus } from '../../domain/models'
import Icon from './Icon'

interface Props {
  connection: ConnectionState
  stream: StreamStatus | null
}

/** Just an icon while everything is live. Anything else needs words, so nobody misses it. */
export default function StatusBadge({ connection, stream }: Props) {
  const { text, level } = describeStatus(connection, stream)
  const isLive = level === 'good' && stream?.mode === 'live'
  // role="status" makes screen readers announce the text when it changes.
  return (
    <p role="status" className={`status status-${level}`}>
      {isLive ? <Icon name="live" label={text} side="left" /> : text}
    </p>
  )
}
