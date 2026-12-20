import EditsPerMinute from './components/EditsPerMinute'
import LiveFeed from './components/LiveFeed'
import StatusBadge from './components/StatusBadge'
import TopPages from './components/TopPages'
import { usePulse } from './hooks/usePulse'
import './styles.css'

export default function App() {
  const { edits, stats, status, connection } = usePulse()
  // Without our own connection, the numbers on screen stop changing.
  const isStale = connection === 'reconnecting'

  return (
    <main>
      <header className="page-header">
        <h1>WikiPulse</h1>
        <StatusBadge connection={connection} stream={status} />
      </header>
      <div className={isStale ? 'numbers stale' : 'numbers'}>
        <EditsPerMinute stats={stats} isStale={isStale} />
        <TopPages pages={stats?.topPages ?? []} isStale={isStale} />
      </div>
      <LiveFeed edits={edits} />
    </main>
  )
}
