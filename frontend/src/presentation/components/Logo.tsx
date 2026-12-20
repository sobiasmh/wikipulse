/** A pulse line in a rounded square. Decoration only, because the name is next to it. */
export default function Logo() {
  return (
    <svg className="logo" viewBox="0 0 40 40" aria-hidden="true">
      <rect width="40" height="40" rx="10" />
      <polyline points="7,21 14,21 18,11 23,29 27,21 33,21" />
    </svg>
  )
}
