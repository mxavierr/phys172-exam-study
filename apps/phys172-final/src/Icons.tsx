const s = { fill: "none", stroke: "currentColor", strokeWidth: 1.6, strokeLinecap: "round", strokeLinejoin: "round" } as const;

export const Logo = () => (
  <svg width="29" height="36" viewBox="20 10 80 100" aria-hidden="true">
    <g style={{ fill: "var(--ink)" }}>
      {[[30, 20], [50, 20], [70, 20], [30, 40], [30, 60], [50, 60], [70, 60], [30, 80], [30, 100], [50, 100]].map(([x, y]) => (
        <circle key={`${x}-${y}`} cx={x} cy={y} r="8.5" />
      ))}
    </g>
    <circle cx="90" cy="40" r="8.5" style={{ fill: "var(--given)" }} />
    <circle cx="90" cy="80" r="8.5" style={{ fill: "var(--find)" }} />
    <circle cx="70" cy="100" r="8.5" style={{ fill: "var(--correct)" }} />
  </svg>
);

export const Check = ({ size = 16 }: { size?: number }) => (
  <svg width={size} height={size} viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8.5l3.2 3L13 4.5" {...s} strokeWidth={2} /></svg>
);
export const Cross = ({ size = 16 }: { size?: number }) => (
  <svg width={size} height={size} viewBox="0 0 16 16" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8" {...s} strokeWidth={2} /></svg>
);
export const Calendar = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><rect x="1.5" y="2.5" width="11" height="10" rx="2" {...s} /><path d="M1.5 6h11M4.5 1v3M9.5 1v3" {...s} /></svg>
);
export const Flame = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M7 1.5c.4 2-2.8 3.4-2.8 6.3a2.8 2.8 0 005.6 0c0-1.2-.6-2-1.2-2.7.1 1.1-.4 1.7-1 1.9C8.4 5 8.2 3 7 1.5z" {...s} /></svg>
);
export const Loop = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M11.5 5A4.8 4.8 0 003 4.2M2.5 9a4.8 4.8 0 008.5.8M3 1.5v2.8h2.8M11 12.5V9.7H8.2" {...s} /></svg>
);
export const Sun = () => (
  <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><circle cx="9" cy="9" r="3.4" {...s} /><path d="M9 1.5v2M9 14.5v2M1.5 9h2M14.5 9h2M3.7 3.7l1.4 1.4M12.9 12.9l1.4 1.4M3.7 14.3l1.4-1.4M12.9 5.1l1.4-1.4" {...s} /></svg>
);
export const Moon = () => (
  <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="M14.5 11.2A6 6 0 016.8 3.5a6 6 0 107.7 7.7z" {...s} /></svg>
);
export const Download = () => (
  <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="M9 2.5v9M5.2 7.8L9 11.5l3.8-3.7M3 14.5h12" {...s} /></svg>
);
export const Upload = () => (
  <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="M9 11.5v-9M5.2 6.2L9 2.5l3.8 3.7M3 14.5h12" {...s} /></svg>
);
export const Play = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M5 3.2v9.6L12.5 8z" fill="currentColor" /></svg>
);
export const Pause = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M5 3v10M11 3v10" {...s} strokeWidth={2.2} /></svg>
);
export const Skip = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 3.2v9.6L10 8zM12.5 3v10" {...s} /></svg>
);
export const Arrow = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M2.5 8h10.5M9 4l4 4-4 4" {...s} strokeWidth={1.8} /></svg>
);
export const Similar = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M13 6.5A5.2 5.2 0 003.6 4.4M3 9.5a5.2 5.2 0 009.4 2.1M3.3 1.8v2.9h2.9M12.7 14.2v-2.9H9.8" {...s} strokeWidth={1.8} /></svg>
);
export const Video = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><rect x="1.5" y="3.5" width="9" height="9" rx="2" {...s} /><path d="M10.5 7l4-2.5v7l-4-2.5" {...s} /></svg>
);
