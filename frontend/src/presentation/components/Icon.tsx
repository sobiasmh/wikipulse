// Simple line drawings on a 24 by 24 grid. Each one takes the colour and size of its text.
const paths = {
  arrowUp: 'M12 20V5M5 12l7-7 7 7',
  bot: 'M5 9h14v10H5zM12 9V5M12 4v.01M9 13v2M15 13v2M2 13v3M22 13v3',
  chart: 'M5 20V11M12 20V4M19 20v-6',
  clock: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M12 7v5l3 2',
  connected: 'M3 9.5a13 13 0 0 1 18 0M7 13.8a7.2 7.2 0 0 1 10 0M12 18.5v.01',
  disconnected: 'M3 9.5a13 13 0 0 1 18 0M7 13.8a7.2 7.2 0 0 1 10 0M12 18.5v.01M4 3l16 18',
  list: 'M4 6h16M4 12h16M4 18h10',
  newPage: 'M6 3h8l4 4v14H6zM12 10v7M8.5 13.5h7',
  pause: 'M8 5v14M16 5v14',
  play: 'M7 4.5v15l12-7.5z',
  pulse: 'M2 12h5l3-8 4 16 3-8h5',
  shield: 'M12 3l8 3v6c0 4.5-3.2 7.8-8 9-4.8-1.2-8-4.5-8-9V6zM12 8v4.5M12 16v.01',
  sparkle: 'M11 4l2 6 6 2-6 2-2 6-2-6-6-2 6-2zM19 3v4M17 5h4',
  user: 'M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8M4.5 20.5c.8-3.8 3.8-5.5 7.5-5.5s6.7 1.7 7.5 5.5',
  warning: 'M12 3.5 2 20.5h20zM12 10v4.5M12 17.5v.01',
}

export type IconName = keyof typeof paths

/** Decoration only, so it is hidden from screen readers. Always put words next to it. */
export default function Icon({ name }: { name: IconName }) {
  return (
    <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d={paths[name]} />
    </svg>
  )
}
