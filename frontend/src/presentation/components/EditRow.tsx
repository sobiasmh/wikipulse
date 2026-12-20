import { memo } from 'react'
import type { Edit } from '../../domain/models'
import { formatSizeChange, formatTime } from '../format'

// Titles, users and comments are written by strangers. React shows them as plain text,
// so any HTML inside them is displayed, not run. <bdi> keeps right-to-left text, such as
// Persian, from jumbling the text around it.
function EditRow({ edit }: { edit: Edit }) {
  const title = <bdi>{edit.title}</bdi>
  return (
    <li className="edit-row">
      <time dateTime={edit.happenedAt.toISOString()}>{formatTime(edit.happenedAt)}</time>{' '}
      {edit.url ? (
        <a href={edit.url} target="_blank" rel="noreferrer">
          {title}
        </a>
      ) : (
        title
      )}{' '}
      {edit.type === 'new' && <span className="badge">New page</span>}{' '}
      {edit.isBot && <span className="badge">Bot</span>}
      <p className="edit-details">
        {edit.wiki} · <bdi>{edit.user}</bdi> · {formatSizeChange(edit.sizeChange)}
      </p>
      {edit.comment && (
        <p className="edit-comment" dir="auto">
          {edit.comment}
        </p>
      )}
    </li>
  )
}

// New edits arrive several times a second. memo skips the rows that have not changed.
export default memo(EditRow)
