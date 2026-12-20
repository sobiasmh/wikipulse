import { useState } from 'react'
import type { Edit } from '../../domain/models'

export default function LiveFeed({ edits }: { edits: Edit[] }) {
  const [wiki, setWiki] = useState('')

  const shown = wiki ? edits.filter((edit) => edit.wiki === wiki) : edits

  return (
    <div className="live-feed">
      <h2>Live feed</h2>
      <input
        placeholder="Filter by wiki, e.g. enwiki"
        value={wiki}
        onChange={(event) => setWiki(event.target.value.trim())}
      />
      <ul>
        {shown.map((edit, index) => (
          <li key={index}>
            <strong>{edit.title}</strong> <span>{edit.wiki}</span> by {edit.user}
            {edit.comment && <em> ({edit.comment})</em>}
          </li>
        ))}
      </ul>
    </div>
  )
}
