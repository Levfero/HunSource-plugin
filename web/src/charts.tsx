// Small drawings of numbers. Whatever they show is also written next to them, so they are hidden from screen readers.

import { type PointerEvent, useState } from "react";
import { percent } from "./format";

/** How much of something is there, as a circle around the percentage. */
export function Ring({ done, all, label }: { done: number; all: number; label: string }) {
  const part = all > 0 ? Math.min(done / all, 1) : 1;
  return (
    <svg className={part < 1 ? "ring" : "ring whole"} viewBox="0 0 40 40" role="img" aria-label={label}>
      <circle cx="20" cy="20" r="17" />
      {part > 0 && (
        <circle
          className="part"
          cx="20"
          cy="20"
          r="17"
          pathLength="100"
          strokeDasharray={`${part * 100} 100`}
        />
      )}
      <text x="20" y="20">
        {percent(done, all)}
      </text>
    </svg>
  );
}

/** One bar cut into parts. `kind` is the class that gives the colour, and `now` puts a mark before a part. */
export type Part = { kind: string; amount: number; tip?: string; now?: boolean };

export function PartsBar({ parts }: { parts: Part[] }) {
  const shown = parts.filter(({ amount }) => amount > 0);
  const all = shown.reduce((total, { amount }) => total + amount, 0);
  if (all === 0) {
    return null;
  }
  return (
    <span className="parts" aria-hidden="true">
      {shown.map(({ kind, amount, tip, now }) => (
        <span
          key={kind}
          className={`piece ${kind}${now ? " now" : ""}`}
          title={tip}
          style={{ flexGrow: (amount / all) * 100 }}
        />
      ))}
    </span>
  );
}

/** `kind` is the class that gives the colour. The filled one can be told apart without seeing the colours too. */
type Line = { kind: string; values: number[]; isFilled?: boolean };

/** Lines on one scale, with as many values each, the newest at the right end. Pointing at one tells it to `onPoint`. */
export function Spark(props: { lines: Line[]; room: number; onPoint: (index: number | null) => void }) {
  const { lines, room, onPoint } = props;
  const [pointed, setPointed] = useState<number | null>(null);
  const count = lines[0]?.values.length ?? 0;
  const most = Math.max(...lines.flatMap(({ values }) => values), 1);
  const first = room - count; // it grows from the right while there are only a few
  const drawn = lines.map((line) => ({
    ...line,
    points: line.values.map((value, index) => `${first + index},${1 - value / most}`).join(" "),
  }));

  function point(index: number | null) {
    setPointed(index);
    onPoint(index);
  }

  function follow(event: PointerEvent<SVGSVGElement>) {
    const { left, width } = event.currentTarget.getBoundingClientRect();
    const index = Math.round(((event.clientX - left) / width) * (room - 1)) - first;
    point(index >= 0 && index < count ? index : null);
  }

  return (
    <svg
      className="spark"
      viewBox={`0 0 ${room - 1} 1`}
      preserveAspectRatio="none"
      aria-hidden="true"
      onPointerMove={follow}
      onPointerLeave={() => point(null)}
    >
      <line className="base" x1="0" x2={room - 1} y1="1" y2="1" />
      {count > 1 &&
        drawn.map(({ kind, points, isFilled }) => (
          <g key={kind} className={kind}>
            {isFilled && <polygon points={`${first},1 ${points} ${room - 1},1`} />}
            <polyline points={points} />
          </g>
        ))}
      {pointed !== null && <line x1={first + pointed} x2={first + pointed} y1="0" y2="1" />}
    </svg>
  );
}
