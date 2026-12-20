import type { Edit } from '../../domain/models'
import { formatTime } from '../format'
import Icon from './Icon'

/** Which wiki, what kind of edit, who and when. */
export default function EditDetails({ edit }: { edit: Edit }) {
  return (
    <p className="edit-details">
      <span className="wiki-tag">{edit.wiki}</span>
      {edit.type === 'new' && (
        <span className="badge">
          <Icon name="newPage" /> New page
        </span>
      )}
      {edit.isBot && (
        <span className="badge">
          <Icon name="bot" /> Bot
        </span>
      )}
      <span>
        <Icon name="user" /> <bdi>{edit.user}</bdi>
      </span>
      <span>
        <Icon name="clock" />{' '}
        <time dateTime={edit.happenedAt.toISOString()}>{formatTime(edit.happenedAt)}</time>
      </span>
    </p>
  )
}
