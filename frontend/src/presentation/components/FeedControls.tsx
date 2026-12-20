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
        className={filter.wiki ? 'in-use' : ''}
        value={filter.wiki}
        onChange={(event) => onWikiChange(event.target.value)}
      >
        <option value="">All wikis</option>
        {wikis.map((wiki) => (
          <option key={wiki}>{wiki}</option>
        ))}
      </select>
      <button
        type="button"
        className={filter.hideBots ? 'in-use' : ''}
        onClick={() => onHideBotsChange(!filter.hideBots)}
      >
        <Icon
          name={filter.hideBots ? 'noBots' : 'bot'}
          label={filter.hideBots ? 'Show bots' : 'Hide bots'}
          side="below"
        />
      </button>
      <button type="button" className={isPaused ? 'in-use' : ''} onClick={onTogglePause}>
        <Icon
          name={isPaused ? 'play' : 'pause'}
          label={isPaused ? 'Resume feed' : 'Pause feed'}
          side="below"
        />
      </button>
    </div>
  )
}
