import type { PageCount } from '../../domain/models'
import { formatCount } from '../format'

export default function TopPages({ pages }: { pages: PageCount[] }) {
  return (
    <section className="top-pages" aria-labelledby="top-pages-title">
      <h2 id="top-pages-title">Most-edited pages</h2>
      <p className="hint">All wikis, last 5 minutes</p>
      <ol>
        {pages.map((page) => (
          <li key={`${page.wiki}:${page.title}`}>
            <strong>{page.title}</strong> <span>{page.wiki}</span>{' '}
            <span className="page-edits">
              {formatCount(page.edits)} {page.edits === 1 ? 'edit' : 'edits'}
            </span>
          </li>
        ))}
      </ol>
    </section>
  )
}
