import { useState } from 'react'
import type { PageCount, PulseStats } from '../../domain/models'
import { formatCount } from '../format'
import Icon from './Icon'

interface Props {
  stats: PulseStats | null
  isStale: boolean
}

export default function TopPages({ stats, isStale }: Props) {
  const [articlesOnly, setArticlesOnly] = useState(false)
  const pages = (articlesOnly ? stats?.topArticles : stats?.topPages) ?? []
  return (
    <section className={`panel top-pages ${isStale ? 'stale' : ''}`} aria-labelledby="top-pages-title">
      <h2 id="top-pages-title">
        <Icon name="list" /> Most-edited pages
      </h2>
      <p className="hint">{isStale ? 'Last known values, not live' : 'All wikis, last 5 minutes'}</p>
      <div className="choices" role="group" aria-label="Pages to count">
        <button type="button" aria-pressed={!articlesOnly} onClick={() => setArticlesOnly(false)}>
          All pages
        </button>
        <button type="button" aria-pressed={articlesOnly} onClick={() => setArticlesOnly(true)}>
          Wikipedia articles
        </button>
      </div>
      {pages.length === 0 && <p className="empty">Waiting for the first edits…</p>}
      <ol>
        {pages.map((page) => (
          <PageItem key={`${page.wiki}:${page.title}`} page={page} most={pages[0].edits} />
        ))}
      </ol>
    </section>
  )
}

// <bdi> keeps right-to-left titles, such as Persian, from jumbling the text around them.
function PageItem({ page, most }: { page: PageCount; most: number }) {
  return (
    <li>
      <div className="page-heading">
        <span className="page-title" title={page.title}>
          <bdi>{page.title}</bdi>
        </span>
        <span className="hint">{page.wiki}</span>
        <span className="page-edits">
          {formatCount(page.edits)} <span className="hint">{page.edits === 1 ? 'edit' : 'edits'}</span>
        </span>
      </div>
      <div className="page-bar">
        <div style={{ width: `${(page.edits / most) * 100}%` }} />
      </div>
    </li>
  )
}
