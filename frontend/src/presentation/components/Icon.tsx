// Simple line drawings on a 24 by 24 grid. Each one takes the colour and size of its text.
const paths = {
  bot: 'M5 9h14v10H5zM12 9V5M12 4v.01M9 13v2M15 13v2M2 13v3M22 13v3',
  noBots: 'M5 9h14v10H5zM12 9V5M12 4v.01M9 13v2M15 13v2M2 13v3M22 13v3M3 3l18 18',
  live: 'M3 9.5a13 13 0 0 1 18 0M7 13.8a7.2 7.2 0 0 1 10 0M12 18.5v.01',
  newPage: 'M6 3h8l4 4v14H6zM12 10v7M8.5 13.5h7',
  pause: 'M8 5v14M16 5v14',
  play: 'M7 4.5v15l12-7.5z',
  warning: 'M12 3.5 2 20.5h20zM12 10v4.5M12 17.5v.01',
}

export type IconName = keyof typeof paths

interface Props {
  name: IconName
  label: string // shown on hover, and read out by screen readers
  side?: 'left' | 'right' | 'below' // where the label appears
}

/** An icon that shows what it means when you point at it. */
export default function Icon({ name, label, side = 'right' }: Props) {
  return (
    <span className="icon" role="img" aria-label={label}>
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d={paths[name]} />
      </svg>
      <span className={`tooltip tooltip-${side}`} aria-hidden="true">
        {label}
      </span>
    </span>
  )
}
