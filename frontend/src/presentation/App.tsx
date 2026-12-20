import EditsPerMinute from './components/EditsPerMinute'
import LiveFeed from './components/LiveFeed'
import Logo from './components/Logo'
import StatusBadge from './components/StatusBadge'
import SummaryCard from './components/SummaryCard'
import TopPages from './components/TopPages'
import VandalismPanel from './components/VandalismPanel'
import { usePulse } from './hooks/usePulse'
import './styles.css'

export default function App() {
  const { edits, wikis, stats, status, trend, summary, flags, connection } = usePulse()
  // Without our own connection, the numbers on screen stop changing.
  const isStale = connection === 'reconnecting'

  return (
    <main>
      <header className="page-header">
        <Logo />
        <div className="page-name">
          <h1>WikiPulse</h1>
          <p className="hint">What Wikipedia is editing right now</p>
        </div>
        <StatusBadge connection={connection} stream={status} />
      </header>
      <div className="overview">
        <SummaryCard summary={summary} />
        <EditsPerMinute stats={stats} trend={trend} isStale={isStale} />
      </div>
      <div className="lists">
        <TopPages stats={stats} isStale={isStale} />
        <VandalismPanel flags={flags} />
        <LiveFeed edits={edits} wikis={wikis} flags={flags} />
      </div>
    </main>
  )
}
