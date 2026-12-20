import type { PageCount } from '../../domain/models'
import { formatCount } from '../format'

interface Props {
  pages: PageCount[]
  isStale: boolean
}

// <bdi> keeps right-to-left titles, such as Persian, from jumbling the text around them.
export default function TopPages({ pages, isStale }: Props) {
  const most = pages[0]?.edits ?? 1 // the list is already sorted
  return (
    <section className="panel top-pages" aria-labelledby="top-pages-title">
      <h2 id="top-pages-title">Most-edited pages</h2>
      <p className="hint">
        {isStale ? 'Last known values, not live' : 'All wikis, last 5 minutes'}
      </p>
      {pages.length === 0 && <p className="empty">Waiting for the first edits…</p>}
      <ol>
        {pages.map((page) => (
          <li key={`${page.wiki}:${page.title}`}>
            <div className="page-heading">
              <span>
                <bdi>{page.title}</bdi> <span className="hint">{page.wiki}</span>
              </span>
              <span className="page-edits">
                {formatCount(page.edits)} {page.edits === 1 ? 'edit' : 'edits'}
              </span>
            </div>
            <div className="page-bar" style={{ width: `${(page.edits / most) * 100}%` }} />
          </li>
        ))}
      </ol>
    </section>
  )
}
