import type { PulseStats } from '../../domain/models'
import { formatCount } from '../format'

interface Props {
  stats: PulseStats | null
  isStale: boolean
}

export default function EditsPerMinute({ stats, isStale }: Props) {
  return (
    <section className="panel edits-per-minute" aria-labelledby="edits-per-minute-title">
      <h2 id="edits-per-minute-title">Edits per minute</h2>
      <p className="big-number">{stats ? formatCount(stats.editsPerMinute) : '–'}</p>
      <p className="hint">{describe(stats, isStale)}</p>
    </section>
  )
}

function describe(stats: PulseStats | null, isStale: boolean): string {
  if (stats === null) return 'Waiting for the first numbers…'
  if (isStale) return 'Last known value, not live'
  if (stats.isWarmingUp) return 'Warming up: less than a minute of data so far'
  return 'All wikis, last 60 seconds'
}
