const timeFormat = new Intl.DateTimeFormat(undefined, { timeStyle: 'medium' })
const countFormat = new Intl.NumberFormat()
const sizeFormat = new Intl.NumberFormat(undefined, { signDisplay: 'exceptZero' })

export function formatTime(date: Date): string {
  return timeFormat.format(date)
}

export function formatCount(count: number): string {
  return countFormat.format(count)
}

/** Completes "Last …", for example "45 seconds", "minute" or "3 minutes". */
export function formatDuration(seconds: number): string {
  if (seconds < 60) return `${seconds} seconds`
  const minutes = Math.floor(seconds / 60)
  return minutes === 1 ? 'minute' : `${minutes} minutes`
}

/** For example "+120 bytes". An unknown size is not the same as 0. */
export function formatSizeChange(bytes: number | null): string {
  return bytes === null ? 'size unknown' : `${sizeFormat.format(bytes)} bytes`
}
