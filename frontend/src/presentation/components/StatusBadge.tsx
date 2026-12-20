import { describeStatus } from '../../domain/describeStatus'
import type { ConnectionState, StreamStatus } from '../../domain/models'

interface Props {
  connection: ConnectionState
  stream: StreamStatus | null
}

export default function StatusBadge({ connection, stream }: Props) {
  const { text, level } = describeStatus(connection, stream)
  // role="status" makes screen readers announce the text when it changes.
  return (
    <p role="status" className={`status status-${level}`}>
      {text}
    </p>
  )
}
