import { memo } from 'react'
import type { Edit } from '../../domain/models'
import { formatTime } from '../format'
import EditComment from './EditComment'
import SizeChange from './SizeChange'

// Titles, users and comments are written by strangers. React shows them as plain text,
// so any HTML inside them is displayed, not run. <bdi> keeps right-to-left text, such as
// Persian, from jumbling the text around it.
function EditRow({ edit }: { edit: Edit }) {
  const title = <bdi>{edit.title}</bdi>
  return (
    <li className="edit-row">
      <div className="edit-heading">
        <span className="edit-title">
          {edit.url ? (
            <a href={edit.url} target="_blank" rel="noreferrer">
              {title}
            </a>
          ) : (
            title
          )}
        </span>
        <SizeChange bytes={edit.sizeChange} />
      </div>
      <p className="edit-details">
        <span className="wiki-tag">{edit.wiki}</span>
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
