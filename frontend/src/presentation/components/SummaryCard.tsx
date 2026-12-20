import type { Summary } from '../../domain/models'
import { formatTime } from '../format'

export default function SummaryCard({ summary }: { summary: Summary | null }) {
  return (
    <section className="panel summary" aria-labelledby="summary-title">
      <div className="summary-heading">
        <h2 id="summary-title">What’s busy now</h2>
        <span className="badge">{summary?.isSample ? 'Sample, not real AI' : 'AI-generated'}</span>
        <span className="hint">{describeAge(summary)}</span>
      </div>
      {/* aria-live makes screen readers announce a new summary when they are idle. */}
      <p className="summary-text" aria-live="polite">
        {summary?.text ?? describeMissing(summary)}
      </p>
    </section>
  )
}

function describeAge(summary: Summary | null): string {
  if (!summary?.text || !summary.dataTime) return ''
  const time = formatTime(summary.dataTime)
  return summary.isAvailable
    ? `All wikis, at ${time}`
    : `AI unavailable. Last summary, from ${time}`
}

function describeMissing(summary: Summary | null): string {
  return summary === null || summary.isAvailable
    ? 'Waiting for the first summary. It needs about a minute of data.'
    : 'The AI is unavailable right now. Everything else still works.'
}
