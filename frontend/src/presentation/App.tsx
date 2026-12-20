import LiveFeed from './components/LiveFeed'
import { usePulse } from './hooks/usePulse'

export default function App() {
  const { edits, connection } = usePulse()

  return (
    <main>
      <h1>WikiPulse</h1>
      <p role="status">Connection: {connection}</p>
      <LiveFeed edits={edits} />
    </main>
  )
}
