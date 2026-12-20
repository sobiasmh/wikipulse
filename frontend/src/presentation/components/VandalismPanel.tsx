import { memo } from 'react'
import { describeVerdict } from '../../domain/describeVerdict'
import type { Flag } from '../../domain/models'
import EditComment from './EditComment'
import EditDetails from './EditDetails'
import EditTitle from './EditTitle'
import Icon from './Icon'
import Panel from './Panel'

function VandalismPanel({ flags }: { flags: Flag[] }) {
  const active = flags.filter((flag) => flag.isActive)
  return (
    <Panel title="Possible vandalism" className="vandalism">
      <p className="hint">
        All wikis. Hints only: we see an edit’s size and comment, not the changed text.
      </p>
      {active.length === 0 && <p className="empty">No suspicious edits right now.</p>}
      <ul>
        {active.map((flag) => (
          <FlagItem key={flag.edit.id} flag={flag} />
        ))}
      </ul>
    </Panel>
  )
}

function FlagItem({ flag }: { flag: Flag }) {
  return (
    <li className="flag">
      <EditTitle edit={flag.edit} />
      <p className={flag.isStrong ? 'warning strong-sign' : 'warning'}>
        <Icon name="warning" label={flag.isStrong ? 'Strong sign' : 'Weak sign'} />{' '}
        {flag.ruleReasons.join('. ')}.
      </p>
      <EditDetails edit={flag.edit} />
      <EditComment comment={flag.edit.comment} />
      <p className="ai-opinion">{describeVerdict(flag)}</p>
    </li>
  )
}

// New edits arrive several times a second, but flags change rarely.
export default memo(VandalismPanel)
