import type { FeedFilter } from '../../domain/filterEdits'
import Icon from './Icon'

interface Props {
  filter: FeedFilter
  wikis: string[]
  isPaused: boolean
  onWikiChange: (wiki: string) => void
  onHideBotsChange: (hideBots: boolean) => void
  onTogglePause: () => void
}

export default function FeedControls(props: Props) {
  const { filter, wikis, isPaused, onWikiChange, onHideBotsChange, onTogglePause } = props
  return (
    <div className="feed-controls">
      <select
        aria-label="Wiki"
        aria-describedby="filter-hint"
        value={filter.wiki}
        onChange={(event) => onWikiChange(event.target.value)}
      >
        <option value="">All wikis</option>
        {wikis.map((wiki) => (
          <option key={wiki}>{wiki}</option>
        ))}
      </select>
      <label className="switch">
        <input
          type="checkbox"
          role="switch"
          aria-describedby="filter-hint"
          checked={filter.hideBots}
          onChange={(event) => onHideBotsChange(event.target.checked)}
        />
        Hide bots
      </label>
      <button type="button" className="pause-button" onClick={onTogglePause}>
        <Icon name={isPaused ? 'play' : 'pause'} />
        {isPaused ? 'Resume feed' : 'Pause feed'}
      </button>
      <p id="filter-hint" className="hint">
        Filters change the feed only, not the statistics.
      </p>
    </div>
  )
}
