import type { PulseStats } from '../../domain/models'
import { formatCount } from '../format'
import Icon from './Icon'
import TrendLine from './TrendLine'

interface Props {
  stats: PulseStats | null
  trend: number[]
  isStale: boolean
}

export default function EditsPerMinute({ stats, trend, isStale }: Props) {
  return (
    <section
      className={`panel edits-per-minute ${isStale ? 'stale' : ''}`}
      aria-labelledby="edits-per-minute-title"
    >
      <h2 id="edits-per-minute-title">
        <Icon name="chart" /> Edits per minute
      </h2>
      <div className="number-and-trend">
        <div>
          <p className="big-number">{stats ? formatCount(stats.editsPerMinute) : '–'}</p>
          <p className="hint">{describe(stats, isStale)}</p>
        </div>
        <TrendLine values={trend} />
      </div>
    </section>
  )
}

function describe(stats: PulseStats | null, isStale: boolean): string {
  if (stats === null) return 'Waiting for the first numbers…'
  if (isStale) return 'Last known value, not live'
  if (stats.isWarmingUp) return 'Warming up: less than a minute of data so far'
  return 'All wikis, last 60 seconds'
}
