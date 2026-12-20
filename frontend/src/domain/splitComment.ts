export interface CommentParts {
  section: string | null
  text: string
}

// Wikidata's own codes, such as "wbsetclaim-create:2||1" or "undo:0||5|Ana".
const TECHNICAL_TAG = /^wb|^[a-z-]+:\d*\|/

// "[[Page]]" or "[[Page|words to show]]". A colon in front only changes how Wikipedia links it.
const WIKI_LINK = /\[\[:?([^[\]|]+)(?:\|([^[\]]*))?\]\]/g

/**
 * Wikipedia puts the edited section in front of a comment: "/* History *\/ Fixed a date".
 * Wikidata puts a code there instead, which means nothing to most people, so leave it out.
 */
export function splitComment(comment: string): CommentParts {
  const match = /^\/\*(.*?)\*\/(.*)$/s.exec(comment)
  if (!match) return { section: null, text: showLinksAsWords(comment) }
  const label = match[1].trim()
  const section = label === '' || TECHNICAL_TAG.test(label) ? null : label
  return { section, text: showLinksAsWords(match[2]) }
}

function showLinksAsWords(text: string): string {
  return text.replace(WIKI_LINK, (_, page: string, words?: string) => words || page).trim()
}
