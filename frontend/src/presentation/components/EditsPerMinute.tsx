import type { PulseStats } from '../../domain/models'
import { formatCount } from '../format'
import Panel from './Panel'
import TrendLine from './TrendLine'

interface Props {
  stats: PulseStats | null
  trend: number[]
  isStale: boolean
}

export default function EditsPerMinute({ stats, trend, isStale }: Props) {
  return (
    <Panel title="Edits per minute" className="edits-per-minute" isStale={isStale}>
      <div className="number-and-trend">
        <div>
          <p className="big-number">{stats ? formatCount(stats.editsPerMinute) : '–'}</p>
          <p className="hint">{describe(stats, isStale)}</p>
        </div>
        <TrendLine values={trend} />
      </div>
    </Panel>
  )
}

function describe(stats: PulseStats | null, isStale: boolean): string {
  if (stats === null) return 'Waiting for the first numbers…'
  if (isStale) return 'Last known value, not live'
  if (stats.isWarmingUp) return 'Warming up: less than a minute of data so far'
  return 'All wikis, last 60 seconds'
}
