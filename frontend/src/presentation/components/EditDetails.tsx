import type { Edit } from '../../domain/models'
import { formatTime } from '../format'
import Icon from './Icon'

/** Which wiki, what kind of edit, who and when. */
export default function EditDetails({ edit }: { edit: Edit }) {
  return (
    <p className="edit-details">
      <span className="wiki-tag">{edit.wiki}</span>
      {edit.type === 'new' && <Icon name="newPage" label="New page" />}
      {edit.isBot && <Icon name="bot" label="Bot" />}
      <bdi>{edit.user}</bdi>
      <time dateTime={edit.happenedAt.toISOString()}>{formatTime(edit.happenedAt)}</time>
    </p>
  )
}
