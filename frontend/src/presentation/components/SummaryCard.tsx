import type { Summary } from '../../domain/models'
import { formatTime } from '../format'
import Panel from './Panel'

export default function SummaryCard({ summary }: { summary: Summary | null }) {
  return (
    <Panel title="AI pulse summary" className="summary">
      {/* aria-live makes screen readers announce a new summary when they are idle. */}
      <p className="summary-text" aria-live="polite">
        {summary?.text ?? describeMissing(summary)}
      </p>
      <p className="hint">{describeAge(summary)}</p>
    </Panel>
  )
}

function describeAge(summary: Summary | null): string {
  if (!summary?.text || !summary.dataTime) return ''
  if (summary.isSample) return 'A prepared sample, not written by AI.'
  const time = formatTime(summary.dataTime)
  return summary.isAvailable
    ? `Based on edits up to ${time}, on all wikis.`
    : `The AI is unavailable. This is the last summary, from ${time}.`
}

function describeMissing(summary: Summary | null): string {
  return summary === null || summary.isAvailable
    ? 'Waiting for the first summary. It needs about a minute of data.'
    : 'The AI is unavailable right now. Everything else still works.'
}
