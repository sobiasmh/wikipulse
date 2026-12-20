import { formatSizeChange } from '../format'

// The + or − sign carries the meaning, so the colour is only a helper.
export default function SizeChange({ bytes }: { bytes: number | null }) {
  return <span className={`size ${direction(bytes)}`}>{formatSizeChange(bytes)}</span>
}

function direction(bytes: number | null): string {
  if (bytes === null || bytes === 0) return 'size-same'
  return bytes > 0 ? 'size-added' : 'size-removed'
}
