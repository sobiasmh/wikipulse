import { describeStatus } from '../../domain/describeStatus'
import type { ConnectionState, StreamStatus } from '../../domain/models'

interface Props {
  connection: ConnectionState
  stream: StreamStatus | null
}

// Different shapes, so the status does not depend on colour alone.
const icons = { good: '●', waiting: '○', problem: '▲' }

export default function StatusBadge({ connection, stream }: Props) {
  const { text, level } = describeStatus(connection, stream)
  // role="status" makes screen readers announce the text when it changes.
  return (
    <p role="status" className={`status status-${level}`}>
      <span className="status-icon" aria-hidden="true">
        {icons[level]}
      </span>{' '}
      {text}
    </p>
  )
}
