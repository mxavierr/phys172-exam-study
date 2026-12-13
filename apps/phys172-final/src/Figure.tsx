import type { ReactNode } from "react";
import type { Figure, Path, Reveal, Role } from "./api";
import { Rich } from "./Rich";

/* Figure kinds for PHYS 172. Role colours: given blue, find orange, correct green, object amber. */
export function FigureView({ fig, reveal, compact = false, empty }: { fig: Figure | null; reveal?: Reveal | null; compact?: boolean; empty?: string }) {
  void reveal;
  if (!fig) return <div className="fig-empty mono-label">{empty ?? "Text-only question · read the stem"}</div>;
  switch (fig.kind) {
    case "plot2d": return <Plot2D f={fig} />;
    case "plot3d": return <Plot3D f={fig} />;
    case "quiver": return <Quiver f={fig} compact={compact} />;
    case "tables": return <Tables f={fig} />;
    default: return <div className="fig-empty mono-label">Figure</div>;
  }
}

type F<K extends Figure["kind"]> = Extract<Figure, { kind: K }>;
const C: Record<Role | "rule" | "paper", string> = {
  given: "var(--given)", find: "var(--find)", correct: "var(--correct)", object: "var(--amber)",
  ink: "var(--ink)", muted: "var(--muted)", rule: "var(--rule)", paper: "var(--paper)",
};

function Defs() {
  return (
    <defs>
      {(["given", "find", "correct", "object", "ink", "muted"] as const).map((k) => (
        <marker key={k} id={`ah-${k}`} viewBox="0 0 10 10" refX="5" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
          <path d="M0 0L10 5L0 10z" style={{ fill: C[k] }} />
        </marker>
      ))}
    </defs>
  );
}

/** Polyline; `arrow` puts an orientation arrowhead at the middle. */
function Line({ pts, p, sw = 2.2 }: { pts: [number, number][]; p: Path; sw?: number }) {
  if (pts.length < 2) return null;
  const d = pts.map(([a, b], i) => `${i ? "L" : "M"}${a.toFixed(2)} ${b.toFixed(2)}`).join(" ") + (p.closed ? " Z" : "");
  const mid = Math.floor(pts.length / 2);
  return (
    <g>
      <path d={d} fill={p.fill ? C[p.role] : "none"} fillOpacity={p.fill ? 0.18 : 0} style={{ stroke: C[p.role] }}
        strokeWidth={sw} strokeDasharray={p.dash ? "5 4" : undefined} strokeLinejoin="round" strokeLinecap="round" />
      {p.arrow && pts.length > 2 && (
        <line x1={pts[mid - 1][0]} y1={pts[mid - 1][1]} x2={pts[mid][0]} y2={pts[mid][1]} style={{ stroke: C[p.role] }}
          strokeWidth={sw} markerEnd={`url(#ah-${p.role})`} />
      )}
    </g>
  );
}

function Svg({ w, h, children, label }: { w: number; h: number; children: ReactNode; label: string }) {
  return (
    <svg viewBox={`0 0 ${w} ${h}`} role="img" aria-label={label} style={{ maxWidth: 460 }}>
      <Defs />
      {children}
    </svg>
  );
}

function Plot2D({ f }: { f: F<"plot2d"> }) {
  const W = 400, H = 400 * Math.min(1.2, Math.max(0.6, (f.yr[1] - f.yr[0]) / (f.xr[1] - f.xr[0])));
  const sx = W / (f.xr[1] - f.xr[0]), sy = H / (f.yr[1] - f.yr[0]);
  const s = Math.min(sx, sy);
  const ox = (W - s * (f.xr[1] - f.xr[0])) / 2, oy = (H - s * (f.yr[1] - f.yr[0])) / 2;
  const X = (x: number) => ox + (x - f.xr[0]) * s;
  const Y = (y: number) => H - oy - (y - f.yr[0]) * s;
  return (
    <Svg w={W} h={H} label="Region">
      <line x1={X(f.xr[0])} x2={X(f.xr[1])} y1={Y(0)} y2={Y(0)} style={{ stroke: C.muted }} strokeWidth={1.2} markerEnd="url(#ah-muted)" />
      <line x1={X(0)} x2={X(0)} y1={Y(f.yr[0])} y2={Y(f.yr[1])} style={{ stroke: C.muted }} strokeWidth={1.2} markerEnd="url(#ah-muted)" />
      <text x={X(f.xr[1]) - 4} y={Y(0) - 8} className="sv-var sv-muted" fontSize={16} textAnchor="end">x</text>
      <text x={X(0) + 8} y={Y(f.yr[1]) + 16} className="sv-var sv-muted" fontSize={16}>y</text>
      {f.paths.map((p, i) => <Line key={i} p={p} pts={p.pts.map(([a, b]) => [X(a), Y(b)] as [number, number])} />)}
      {f.labels.map((l, i) => <text key={i} x={X(l.x)} y={Y(l.y)} fontSize={18} textAnchor="middle" style={{ fill: C[l.role] }} className="sv-num">{l.t}</text>)}
    </Svg>
  );
}

/** Fixed oblique view: x toward the viewer-left, y right, z up. */
function proj([x, y, z]: number[]): [number, number] {
  return [y - 0.55 * x, -(z - 0.32 * x)];
}

function Plot3D({ f }: { f: F<"plot3d"> }) {
  const A = f.axes;
  const all = [...f.paths.flatMap((p) => p.pts), [A, 0, 0], [0, A, 0], [0, 0, A], [-A * 0.3, 0, 0], [0, -A * 0.3, 0], [0, 0, -A * 0.3]].map(proj);
  const xs = all.map((p) => p[0]), ys = all.map((p) => p[1]);
  const minX = Math.min(...xs), maxX = Math.max(...xs), minY = Math.min(...ys), maxY = Math.max(...ys);
  const W = 400, s = (W - 40) / Math.max(maxX - minX, maxY - minY, 1e-6);
  const H = Math.max(240, (maxY - minY) * s + 40);
  const T = (p: number[]): [number, number] => { const [a, b] = proj(p); return [20 + (a - minX) * s, 20 + (b - minY) * s]; };
  const axes: [string, number[]][] = [["x", [A, 0, 0]], ["y", [0, A, 0]], ["z", [0, 0, A]]];
  return (
    <Svg w={W} h={H} label="Solid">
      {axes.map(([n, e]) => {
        const [x1, y1] = T([0, 0, 0]), [x2, y2] = T(e);
        return (
          <g key={n}>
            <line x1={x1} y1={y1} x2={x2} y2={y2} style={{ stroke: C.muted }} strokeWidth={1.2} markerEnd="url(#ah-muted)" />
            <text x={x2 + 6} y={y2 + 4} className="sv-var sv-muted" fontSize={15}>{n}</text>
          </g>
        );
      })}
      {f.paths.map((p, i) => <Line key={i} p={p} sw={p.role === "object" || p.role === "muted" ? 1.4 : 2.4} pts={p.pts.map(T)} />)}
      {f.labels.map((l, i) => {
        const [a, b] = T(l.p);
        return (
          <g key={i}>
            <circle cx={a} cy={b} r={4} style={{ fill: C[l.role] }} />
            {l.t && <text x={a + 7} y={b - 6} fontSize={16} style={{ fill: C[l.role] }} className="sv-var">{l.t}</text>}
          </g>
        );
      })}
    </Svg>
  );
}

/** Vector field. Arrow length ∝ |F| on the shared scale; zero vectors drawn as dots. */
function Quiver({ f, compact }: { f: F<"quiver">; compact?: boolean }) {
  const W = 300, pad = 18, s = (W - 2 * pad) / (2 * f.r);
  const X = (x: number) => pad + (x + f.r) * s, Y = (y: number) => W - pad - (y + f.r) * s;
  const cell = (2 * f.r) / 8, maxLen = cell * 0.9 * s;
  return (
    <svg viewBox={`0 0 ${W} ${W}`} role="img" aria-label="Vector field" style={{ maxWidth: compact ? 220 : 380 }}>
      <Defs />
      <line x1={X(-f.r)} x2={X(f.r)} y1={Y(0)} y2={Y(0)} style={{ stroke: C.rule }} strokeWidth={1} />
      <line x1={X(0)} x2={X(0)} y1={Y(-f.r)} y2={Y(f.r)} style={{ stroke: C.rule }} strokeWidth={1} />
      {f.vecs.map(([x, y, u, v], i) => {
        const m = Math.hypot(u, v);
        if (m < 1e-9) return <circle key={i} cx={X(x)} cy={Y(y)} r={2.4} style={{ fill: C.ink }} />;
        const len = (m / f.scale) * maxLen;
        const dx = (u / m) * len, dy = (v / m) * len;
        return <line key={i} x1={X(x) - dx / 2} y1={Y(y) + dy / 2} x2={X(x) + dx / 2} y2={Y(y) - dy / 2}
          style={{ stroke: C.given }} strokeWidth={1.6} strokeLinecap="round" markerEnd="url(#ah-given)" />;
      })}
    </svg>
  );
}

function Tables({ f }: { f: F<"tables"> }) {
  return (
    <div className="fig-table">
      {f.tables.map((t, k) => (
        <div key={k} style={{ marginBottom: 14 }}>
          <span className="mono-label">{t.title}</span>
          <table>
            <thead><tr>{t.head.map((h, i) => <th key={i}>{h}</th>)}</tr></thead>
            <tbody>{t.rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j} className={j === 0 ? "q" : ""}><Rich text={c} /></td>)}</tr>)}</tbody>
          </table>
        </div>
      ))}
    </div>
  );
}
