const timeFormat = new Intl.DateTimeFormat(undefined, { timeStyle: 'medium' })
const countFormat = new Intl.NumberFormat()
const sizeFormat = new Intl.NumberFormat(undefined, { signDisplay: 'exceptZero' })

export function formatTime(date: Date): string {
  return timeFormat.format(date)
}

export function formatCount(count: number): string {
  return countFormat.format(count)
}

/** For example "+120 bytes". An unknown size is not the same as 0. */
export function formatSizeChange(bytes: number | null): string {
  return bytes === null ? 'size unknown' : `${sizeFormat.format(bytes)} bytes`
}
