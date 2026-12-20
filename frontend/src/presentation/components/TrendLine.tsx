import { formatCount, formatDuration } from '../format'

const WIDTH = 300
const HEIGHT = 40

/** Edits per minute over time, with one value for each second. The newest is on the right. */
export default function TrendLine({ values }: { values: number[] }) {
  if (values.length < 2) return null

  const low = Math.min(...values)
  const high = Math.max(...values)
  // The scale starts at 0, so a small change does not look like a big one.
  const top = Math.max(high, 1) * 1.1
  const toY = (value: number) => HEIGHT - (value / top) * HEIGHT

  const step = WIDTH / (values.length - 1)
  const line = values.map((value, n) => `${(n * step).toFixed(1)},${toY(value).toFixed(1)}`).join(' ')
  const latest = values[values.length - 1]

  return (
    <figure className="trend">
      <div className="trend-plot">
        <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} preserveAspectRatio="none" aria-hidden="true">
          <polygon points={`0,${HEIGHT} ${line} ${WIDTH},${HEIGHT}`} />
          <polyline points={line} />
        </svg>
        <span className="trend-dot" style={{ top: `${(toY(latest) / HEIGHT) * 100}%` }} />
      </div>
      <figcaption className="hint">
        Last {formatDuration(values.length)}: low {formatCount(low)}, high {formatCount(high)}
      </figcaption>
    </figure>
  )
}
