import { splitComment } from '../../domain/splitComment'

/** Long comments are cut, so pointing at one shows it all. */
export default function EditComment({ comment }: { comment: string }) {
  const { section, text } = splitComment(comment)
  if (!section && !text) return null
  return (
    <p className="edit-comment" dir="auto" title={text}>
      {section && <bdi className="section-label">{section}</bdi>} {text}
    </p>
  )
}
