import type { Edit } from '../../domain/models'

// Titles, users and comments are written by strangers. React shows them as plain text,
// so any HTML inside them is displayed, not run. <bdi> keeps right-to-left text, such as
// Persian, from jumbling the text around it. Long titles are cut, so pointing shows it all.
export default function EditTitle({ edit }: { edit: Edit }) {
  const title = <bdi>{edit.title}</bdi>
  return (
    <span className="edit-title" title={edit.title}>
      {edit.url ? (
        <a href={edit.url} target="_blank" rel="noreferrer">
          {title}
        </a>
      ) : (
        title
      )}
    </span>
  )
}
