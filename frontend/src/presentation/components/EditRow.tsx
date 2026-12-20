import { memo } from 'react'
import type { Edit } from '../../domain/models'
import { formatTime } from '../format'
import EditComment from './EditComment'
import EditTitle from './EditTitle'
import SizeChange from './SizeChange'

interface Props {
  edit: Edit
  isFlagged: boolean
}

function EditRow({ edit, isFlagged }: Props) {
  return (
    <li className={isFlagged ? 'edit-row flagged' : 'edit-row'}>
      <div className="edit-heading">
        <EditTitle edit={edit} />
        <SizeChange bytes={edit.sizeChange} />
      </div>
      <p className="edit-details">
        <span className="wiki-tag">{edit.wiki}</span>
        {isFlagged && (
          <span className="flag-label">
            <span aria-hidden="true">⚠</span> Possible vandalism
          </span>
        )}
        {edit.type === 'new' && <span className="badge">New page</span>}
        {edit.isBot && <span className="badge">Bot</span>}
        <bdi>{edit.user}</bdi>
        <time dateTime={edit.happenedAt.toISOString()}>{formatTime(edit.happenedAt)}</time>
      </p>
      <EditComment comment={edit.comment} />
    </li>
  )
}

// New edits arrive several times a second. memo skips the rows that have not changed.
export default memo(EditRow)
