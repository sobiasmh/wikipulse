import { memo } from 'react'
import { describeVerdict } from '../../domain/describeVerdict'
import type { Flag } from '../../domain/models'
import EditComment from './EditComment'
import EditDetails from './EditDetails'
import EditTitle from './EditTitle'
import Icon from './Icon'

function VandalismPanel({ flags }: { flags: Flag[] }) {
  const active = flags.filter((flag) => flag.isActive)
  return (
    <section className="panel vandalism" aria-labelledby="vandalism-title">
      <h2 id="vandalism-title">
        <Icon name="shield" /> Possible vandalism
      </h2>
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
  return (
    <li className="flag">
      <EditTitle edit={flag.edit} />
      <p className="warning">
        <Icon name="warning" /> <strong>{flag.isStrong ? 'Strong sign.' : 'Weak sign.'}</strong>{' '}
        {flag.ruleReasons.join('. ')}.
      </p>
      <EditDetails edit={flag.edit} />
      <EditComment comment={flag.edit.comment} />
      <p className="ai-opinion">
        <Icon name="sparkle" /> {describeVerdict(flag)}
      </p>
    </li>
  )
}

// New edits arrive several times a second, but flags change rarely.
export default memo(VandalismPanel)
