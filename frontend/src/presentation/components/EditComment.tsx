import { splitComment } from '../../domain/splitComment'

export default function EditComment({ comment }: { comment: string }) {
  const { section, text } = splitComment(comment)
  if (!section && !text) return null
  return (
    <p className="edit-comment" dir="auto">
      {section && <bdi className="section-label">{section}</bdi>} {text}
    </p>
  )
}
