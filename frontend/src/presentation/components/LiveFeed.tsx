import { useRef } from 'react'
import { editsSince } from '../../domain/editsSince'
import { filterEdits } from '../../domain/filterEdits'
import type { Edit, Flag } from '../../domain/models'
import { formatCount } from '../format'
import { useFeedFilter } from '../hooks/useFeedFilter'
import { useHeldFeed } from '../hooks/useHeldFeed'
import EditRow from './EditRow'
import FeedControls from './FeedControls'
import Panel from './Panel'

const MAX_ROWS = 200

interface Props {
  edits: Edit[]
  wikis: string[]
  flags: Flag[]
}

export default function LiveFeed({ edits, wikis, flags }: Props) {
  const list = useRef<HTMLUListElement>(null)
  const { filter, setWiki, setHideBots } = useFeedFilter()
  const { shown, isHeld, isPaused, togglePause, setScrolled, resume } = useHeldFeed(edits)

  const rows = filterEdits(shown, filter).slice(0, MAX_ROWS)
  const activeFlags = new Map(
    flags.filter((flag) => flag.isActive).map((flag) => [flag.edit.id, flag]),
  )

  function showNewest() {
    list.current?.scrollTo(0, 0)
    resume()
  }

  return (
    <Panel
      title="Live feed"
      className="live-feed"
      controls={
        <FeedControls
          filter={filter}
          wikis={wikis}
          isPaused={isPaused}
          onWikiChange={setWiki}
          onHideBotsChange={setHideBots}
          onTogglePause={togglePause}
        />
      }
    >
      <p className="hint">
        {isPaused ? describePause(countNew()) : 'Filters change the feed only, not the statistics.'}
      </p>
      <div className="feed-list">
        {/* Someone who pressed pause wants it to stay still, so only offer this after scrolling. */}
        {isHeld && !isPaused && <NewEditsButton count={countNew()} onClick={showNewest} />}
        {rows.length === 0 && (
          <p className="empty">
            {shown.length === 0 ? 'Waiting for the first edits…' : 'No recent edits match the filters.'}
          </p>
        )}
        <ul ref={list} onScroll={(event) => setScrolled(event.currentTarget.scrollTop > 0)}>
          {rows.map((edit) => (
            <EditRow key={edit.id} edit={edit} flag={activeFlags.get(edit.id)} />
          ))}
        </ul>
      </div>
    </Panel>
  )

  /** New edits that match the filters, or null if too many have passed to be sure. */
  function countNew(): number | null {
    const waiting = editsSince(shown, edits)
    return waiting && filterEdits(waiting, filter).length
  }
}

function describePause(count: number | null): string {
  if (count === null) return 'Paused. Many new edits waiting.'
  if (count === 0) return 'Paused. No new edits yet.'
  return `Paused. ${formatCount(count)} new ${count === 1 ? 'edit' : 'edits'} waiting.`
}

function NewEditsButton({ count, onClick }: { count: number | null; onClick: () => void }) {
  if (count === 0) return null
  return (
    <button type="button" className="new-edits" onClick={onClick}>
      {count === null
        ? 'Show the newest edits'
        : `Show ${formatCount(count)} new ${count === 1 ? 'edit' : 'edits'}`}
    </button>
  )
}
