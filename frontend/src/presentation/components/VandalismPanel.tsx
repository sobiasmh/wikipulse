import { memo } from 'react'
import { describeVerdict } from '../../domain/describeVerdict'
import type { Flag } from '../../domain/models'
import { formatTime } from '../format'
import EditComment from './EditComment'
import EditTitle from './EditTitle'

function VandalismPanel({ flags }: { flags: Flag[] }) {
  const active = flags.filter((flag) => flag.isActive)
  return (
    <section className="panel vandalism" aria-labelledby="vandalism-title">
      <h2 id="vandalism-title">Possible vandalism</h2>
      <p className="hint">
        All wikis. Hints only: we see an edit’s size and comment, not the changed text.
      </p>
      {active.length === 0 && <p className="empty">No suspicious edits right now.</p>}
      <ul>
        {active.map((flag) => (
          <FlagItem key={flag.edit.id} flag={flag} />
        ))}
      </ul>
    </section>
  )
}

function FlagItem({ flag }: { flag: Flag }) {
  const { edit, ruleReasons, isStrong } = flag
  return (
    <li className="flag">
      <EditTitle edit={edit} />
      <p className="flag-reason">
        <span aria-hidden="true">⚠</span> {ruleReasons.join('. ')}
      </p>
      <p className="edit-details">
        <span className="badge">{isStrong ? 'Strong sign' : 'Weak sign'}</span>
        <span className="wiki-tag">{edit.wiki}</span>
        <bdi>{edit.user}</bdi>
        <time dateTime={edit.happenedAt.toISOString()}>{formatTime(edit.happenedAt)}</time>
      </p>
      <EditComment comment={edit.comment} />
      <p className="ai-opinion">{describeVerdict(flag)}</p>
    </li>
  )
}

// New edits arrive several times a second, but flags change rarely.
export default memo(VandalismPanel)
