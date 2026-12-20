import { memo } from 'react'
import type { Edit } from '../../domain/models'
import { formatSizeChange, formatTime } from '../format'

// Titles, users and comments are written by strangers. React shows them as plain text,
// so any HTML inside them is displayed, not run.
function EditRow({ edit }: { edit: Edit }) {
  return (
    <li className="edit-row">
      <time dateTime={edit.happenedAt.toISOString()}>{formatTime(edit.happenedAt)}</time>{' '}
      {edit.url ? (
        <a href={edit.url} target="_blank" rel="noreferrer">
          {edit.title}
        </a>
      ) : (
        <strong>{edit.title}</strong>
      )}{' '}
      {edit.type === 'new' && <span className="badge">New page</span>}{' '}
      {edit.isBot && <span className="badge">Bot</span>}{' '}
      <span className="edit-details">
        {edit.wiki} · {edit.user} · {formatSizeChange(edit.sizeChange)}
      </span>
      {edit.comment && <p className="edit-comment">{edit.comment}</p>}
    </li>
  )
}

// New edits arrive several times a second. memo skips the rows that have not changed.
export default memo(EditRow)
