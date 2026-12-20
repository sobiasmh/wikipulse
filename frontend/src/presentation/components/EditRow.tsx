import { memo } from 'react'
import type { Edit, Flag } from '../../domain/models'
import { formatSizeChange } from '../format'
import EditComment from './EditComment'
import EditDetails from './EditDetails'
import EditTitle from './EditTitle'
import Icon from './Icon'

interface Props {
  edit: Edit
  flag?: Flag // only if it is possible vandalism
}

function EditRow({ edit, flag }: Props) {
  return (
    <li className={flag ? 'edit-row flagged' : 'edit-row'}>
      <div className="edit-heading">
        <EditTitle edit={edit} />
        <span className="size">{formatSizeChange(edit.sizeChange)}</span>
      </div>
      <EditDetails edit={edit} />
      <EditComment comment={edit.comment} />
      {flag && (
        <p className="warning">
          <Icon name="warning" /> <strong>Possible vandalism.</strong> {flag.ruleReasons.join('. ')}.
        </p>
      )}
    </li>
  )
}

// New edits arrive several times a second. memo skips the rows that have not changed.
export default memo(EditRow)
