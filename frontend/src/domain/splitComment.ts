export interface CommentParts {
  section: string | null
  text: string
}

/**
 * Wikipedia puts the edited section in front of a comment: "/* History *\/ Fixed a date".
 * Wikidata puts a code there instead, such as "/* wbsetclaim-create:2||1 *\/", so keep its name.
 */
export function splitComment(comment: string): CommentParts {
  const match = /^\/\*(.*?)\*\/(.*)$/s.exec(comment)
  if (!match) return { section: null, text: comment.trim() }
  const label = match[1].trim()
  const section = label.startsWith('wb') ? label.split(':')[0] : label
  return { section: section || null, text: match[2].trim() }
}
