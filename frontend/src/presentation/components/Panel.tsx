import { type ReactNode, useId } from 'react'

interface Props {
  title: string
  className: string
  isStale?: boolean // old numbers, so they should not look live
  controls?: ReactNode // shown next to the title
  children: ReactNode
}

/** The box and heading that every part of the dashboard shares. */
export default function Panel({ title, className, isStale = false, controls, children }: Props) {
  const titleId = useId()
  return (
    <section className={`panel ${className} ${isStale ? 'stale' : ''}`} aria-labelledby={titleId}>
      <div className="panel-heading">
        <h2 id={titleId}>{title}</h2>
        {controls}
      </div>
      {children}
    </section>
  )
}
