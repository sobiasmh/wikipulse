import EditsPerMinute from './components/EditsPerMinute'
import LiveFeed from './components/LiveFeed'
import StatusBadge from './components/StatusBadge'
import TopPages from './components/TopPages'
import { usePulse } from './hooks/usePulse'

export default function App() {
  const { edits, stats, status, connection } = usePulse()

  return (
    <main>
      <h1>WikiPulse</h1>
      <StatusBadge connection={connection} stream={status} />
      <EditsPerMinute stats={stats} />
      <TopPages pages={stats?.topPages ?? []} />
      <LiveFeed edits={edits} />
    </main>
  )
}
