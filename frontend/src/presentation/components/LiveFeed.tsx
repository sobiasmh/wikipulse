import type { Edit } from '../../domain/models'
import { usePause } from '../hooks/usePause'
import { useWikiFilter } from '../hooks/useWikiFilter'
import EditRow from './EditRow'
import WikiFilter from './WikiFilter'

const MAX_ROWS = 200

export default function LiveFeed({ edits }: { edits: Edit[] }) {
  const { shown, isPaused, togglePause } = usePause(edits)
  const { wiki, setWiki, wikis, filtered } = useWikiFilter(shown)

  return (
    <section className="live-feed" aria-labelledby="live-feed-title">
      <h2 id="live-feed-title">Live feed</h2>
      <WikiFilter wiki={wiki} wikis={wikis} onChange={setWiki} />
      <button type="button" onClick={togglePause}>
        {isPaused ? 'Resume feed' : 'Pause feed'}
      </button>
      {filtered.length === 0 && wiki.trim() && <p>No recent edits match “{wiki.trim()}”.</p>}
      <ul>
        {filtered.slice(0, MAX_ROWS).map((edit) => (
          <EditRow key={edit.id} edit={edit} />
        ))}
      </ul>
    </section>
  )
}
