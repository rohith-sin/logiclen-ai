import { motion, useReducedMotion } from "framer-motion";
import { useLayoutEffect, useRef, useState } from "react";
import type { Version } from "../types";

const LEFT = 8;
const LABELS = 220; // room for the labels beside the threads
const STROKE = { expected: "stroke-expected", intended: "stroke-thinking", code: "stroke-code" };
const FILL = { expected: "fill-expected", intended: "fill-thinking", code: "fill-code" };

interface Props {
  values: number[];
  baseline: { version: Version; label: string };
  other: { version: Version; label: string };
  /** Where they part: an index, "end" for after the last element, or null if they never do. */
  parts: number | "end" | null;
  description: string;
}

/** Two versions run along the array as threads and part where they first differ. */
export function Threads({ values, baseline, other, parts, description }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const still = useReducedMotion();
  const [room, setRoom] = useState(1080);
  useLayoutEffect(() => {
    const measure = () => setRoom(box.current?.clientWidth || 1080);
    measure();
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, []);

  // On a phone the labels sit above and below the threads instead of beside them.
  const narrow = room < 640;
  const side = narrow ? 4 : LABELS;
  const tail = narrow ? 24 : 62;
  const cell = Math.min(200, Math.max(56, (room - side - LEFT - tail) / values.length));
  const end = LEFT + values.length * cell + tail;
  const at = parts === null ? null : parts === "end" ? values.length : parts;
  const turn = at === null ? 0 : LEFT + at * cell + (parts === "end" ? 2 : cell * 0.15);
  const high = narrow ? 150 : 138;
  const near = high + 11;
  const low = parts === null ? near : high + 76;
  const otherPath =
    at === null
      ? `M${LEFT} ${near}H${end}`
      : `M${LEFT} ${near}H${turn}C${turn + 34} ${near} ${turn + 16} ${low} ${turn + 54} ${low}H${end}`;
  const draw = { initial: { pathLength: 0 }, animate: { pathLength: 1 } };
  const timing = { duration: still ? 0 : 1, ease: "easeInOut" } as const;

  return (
    <div ref={box} className="overflow-x-auto pb-1">
      <svg
        role="img"
        aria-label={description}
        width={end + side}
        height={low + 34}
        className="block max-w-none font-sans"
        fill="none"
      >
        {values.map((value, index) => {
          const here = index === parts;
          const middle = LEFT + (index + 0.5) * cell;
          return (
            <g key={index}>
              <rect
                x={LEFT + index * cell + 3}
                y={4}
                width={cell - 6}
                height={76}
                rx={6}
                className={here ? "fill-error/15 stroke-error" : "fill-raised"}
                strokeWidth={2}
              />
              <text x={middle} y={52} textAnchor="middle" className="fill-ink font-mono text-[26px]">
                {value}
              </text>
              <text
                x={middle}
                y={104}
                textAnchor="middle"
                className={`font-mono text-[14px] ${here ? "fill-error" : "fill-soft"}`}
              >
                a[{index}]
              </text>
            </g>
          );
        })}
        <motion.path
          d={`M${LEFT} ${high}H${end}`}
          className={STROKE[baseline.version]}
          strokeWidth={6}
          strokeLinecap="round"
          {...draw}
          transition={timing}
        />
        <motion.path
          d={otherPath}
          className={STROKE[other.version]}
          strokeWidth={6}
          strokeLinecap="round"
          {...draw}
          transition={timing}
        />
        <text
          x={narrow ? end : end + 16}
          y={narrow ? high - 14 : parts === null ? high + 1 : high + 6}
          textAnchor={narrow ? "end" : "start"}
          className={`text-[17px] ${FILL[baseline.version]}`}
        >
          {baseline.label}
        </text>
        <text
          x={narrow ? end : end + 16}
          y={narrow ? low + 26 : parts === null ? high + 25 : low + 6}
          textAnchor={narrow ? "end" : "start"}
          className={`text-[17px] ${FILL[other.version]}`}
        >
          {other.label}
        </text>
      </svg>
    </div>
  );
}
