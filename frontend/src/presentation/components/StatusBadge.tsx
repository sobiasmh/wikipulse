import { describeStatus } from '../../domain/describeStatus'
import type { ConnectionState, StreamStatus } from '../../domain/models'
import Icon, { type IconName } from './Icon'

interface Props {
  connection: ConnectionState
  stream: StreamStatus | null
}

// Different shapes, so the status does not depend on colour alone.
const icons: Record<'good' | 'waiting' | 'problem', IconName> = {
  good: 'connected',
  waiting: 'clock',
  problem: 'disconnected',
}

export default function StatusBadge({ connection, stream }: Props) {
  const { text, level } = describeStatus(connection, stream)
  // role="status" makes screen readers announce the text when it changes.
  return (
    <p role="status" className={`status status-${level}`}>
      <Icon name={icons[level]} /> {text}
    </p>
  )
}
