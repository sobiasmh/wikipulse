import type { PulseStats } from '../../domain/models'
import { formatCount } from '../format'

export default function EditsPerMinute({ stats }: { stats: PulseStats | null }) {
  return (
    <section className="edits-per-minute" aria-labelledby="edits-per-minute-title">
      <h2 id="edits-per-minute-title">Edits per minute</h2>
      <p className="big-number">{stats ? formatCount(stats.editsPerMinute) : '–'}</p>
      <p className="hint">
        {stats?.isWarmingUp
          ? 'Warming up: less than a minute of data so far'
          : 'All wikis, last 60 seconds'}
      </p>
    </section>
  )
}
