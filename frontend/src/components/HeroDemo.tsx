import { motion, useReducedMotion } from "framer-motion";
import { RotateCcw } from "lucide-react";
import { useState } from "react";

const ARRAY = [3, 5, 2, 9];
const CELL = 74;
const LEFT = 6;
const END = LEFT + ARRAY.length * CELL + 10;
const PART = LEFT + 3 * CELL; // the code leaves before the last element
const SECONDS = 2.6;

// What the example really prints on this array.
const LANES = [
  { name: "Expected logic", prints: 9, y: 132, end: 132, stroke: "stroke-expected", fill: "fill-expected" },
  { name: "Your thinking", prints: 9, y: 168, end: 168, stroke: "stroke-thinking", fill: "fill-thinking" },
  { name: "Your code", prints: 5, y: 204, end: 248, stroke: "stroke-code", fill: "fill-code" },
];

/** The example student's run: three versions read one array, and the code stops early. */
export function HeroDemo() {
  const [round, setRound] = useState(0);
  const still = useReducedMotion();
  const time = still ? 0 : SECONDS;
  const reach = (index: number) => (time * ((index + 0.5) * CELL)) / (END - LEFT);

  return (
    <figure className="rounded-lg border border-line bg-panel">
      <div className="flex flex-wrap items-center justify-between gap-x-4 border-b border-line px-4 py-2.5">
        <code className="font-mono text-[12px] whitespace-nowrap text-soft sm:text-[14px]">
          for (int i = 1; <mark className="mistake-text bg-transparent text-ink">i &lt; n-1</mark>; i++)
        </code>
        <button className="btn btn-quiet py-1" onClick={() => setRound(round + 1)}>
          <RotateCcw size={14} aria-hidden /> Replay
        </button>
      </div>
      <svg
        key={round}
        viewBox="0 0 440 272"
        fill="none"
        role="img"
        aria-label="On the array 3, 5, 2, 9, the expected logic and the student's thinking print 9. The student's code leaves the loop before the last element and prints 5."
        className="block w-full px-4 py-4"
      >
        {ARRAY.map((value, index) => {
          const missed = index === ARRAY.length - 1;
          const middle = LEFT + (index + 0.5) * CELL;
          return (
            <g key={index}>
              <rect
                x={LEFT + index * CELL + 3}
                y={6}
                width={CELL - 6}
                height={62}
                rx={6}
                className="fill-raised"
              />
              <motion.rect
                x={LEFT + index * CELL + 3}
                y={6}
                width={CELL - 6}
                height={62}
                rx={6}
                strokeWidth={2}
                className={missed ? "fill-error/15 stroke-error" : "stroke-edge"}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: reach(index), duration: still ? 0 : 0.25 }}
              />
              <text x={middle} y={46} textAnchor="middle" className="fill-ink font-mono text-[24px]">
                {value}
              </text>
              <text
                x={middle}
                y={90}
                textAnchor="middle"
                className={`font-mono text-[13px] ${missed ? "fill-error" : "fill-soft"}`}
              >
                a[{index}]
              </text>
            </g>
          );
        })}
        {LANES.map(({ name, prints, y, end, stroke, fill }) => (
          <g key={name}>
            <motion.path
              d={`M${LEFT + 4} ${y}H${PART - 14}C${PART + 14} ${y} ${PART + 2} ${end} ${PART + 32} ${end}H${END}`}
              className={stroke}
              strokeWidth={6}
              strokeLinecap="round"
              initial={{ pathLength: 0 }}
              animate={{ pathLength: 1 }}
              transition={{ duration: time, ease: "linear" }}
            />
            <motion.g
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: time, duration: still ? 0 : 0.3 }}
            >
              <text x={END + 12} y={end - 2} className={`text-[14px] font-medium ${fill}`}>
                {name}
              </text>
              <text x={END + 12} y={end + 15} className="fill-ink text-[14px]">
                prints {prints}
              </text>
            </motion.g>
          </g>
        ))}
      </svg>
    </figure>
  );
}
