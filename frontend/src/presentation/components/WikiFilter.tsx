interface Props {
  wiki: string
  wikis: string[] // suggestions
  onChange: (wiki: string) => void
}

export default function WikiFilter({ wiki, wikis, onChange }: Props) {
  return (
    <div className="wiki-filter">
      <label htmlFor="wiki-filter">Filter by wiki</label>
      <input
        id="wiki-filter"
        type="search"
        list="wiki-names"
        placeholder="For example, enwiki"
        aria-describedby="wiki-filter-hint"
        value={wiki}
        onChange={(event) => onChange(event.target.value)}
      />
      <datalist id="wiki-names">
        {wikis.map((name) => (
          <option key={name} value={name} />
        ))}
      </datalist>
      <p id="wiki-filter-hint" className="hint">
        Filters the feed only, not the statistics.
      </p>
    </div>
  )
}
