import type { Flag } from './models'

/** The AI's opinion in words. It is only an opinion, so it never says the edit is bad. */
export function describeVerdict({ verdict, aiReason }: Flag): string {
  const reason = aiReason ? ` ${aiReason}` : ''
  switch (verdict) {
    case 'waiting':
      return 'Waiting for the AI’s opinion…'
    case 'suspicious':
      return `AI opinion: suspicious.${reason}`
    case 'probablyFine':
      return `AI opinion: probably fine.${reason}`
    case 'notChecked':
      return 'Not checked by the AI.'
  }
}
