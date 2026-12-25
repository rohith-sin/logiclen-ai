import { motion } from "framer-motion";
import { Check, X } from "lucide-react";
import { useEffect, useRef } from "react";
import { VERSIONS } from "../content";
import { narrows, sorts } from "../families";
import { findSpan } from "../highlight";
import { action, compared, shown as show, STATUS, truth, type PanelState } from "../playback";
import type { Replay, Shape, Split, Version } from "../types";

const LOOK = {
  expected: { top: "border-t-expected", from: "The checked solution", cell: "border-expected bg-expected/20", line: "border-expected bg-expected/15", pointer: "text-expected" },
  intended: { top: "border-t-thinking", from: "The steps you confirmed", cell: "border-thinking bg-thinking/25", line: "border-thinking bg-thinking/20", pointer: "text-thinking" },
  code: { top: "border-t-code", from: "The C you wrote", cell: "border-code bg-code/20", line: "border-code bg-code/15", pointer: "text-code" },
};

/** Coral for a mistake in the code, amber for a mistake in the thinking. */
export const TONE = {
  implementation: { text: "text-error", box: "border-error bg-error/12", line: "border-error bg-error/20", mark: "border-b-2 border-error" },
  conceptual: { text: "text-warning", box: "border-warning bg-warning/10", line: "border-warning bg-warning/15", mark: "border-b-2 border-warning" },
};

interface Props {
  version: Version;
  shape: Shape;
  run: Replay["runs"][Version];
  state: PanelState;
  /** This version's mistake, once playback has reached it. */
  split: Split | null;
  expectedOutput: string;
  /** Seconds that a movement takes. */
  pace: number;
  shown: boolean;
  /** Lets the program fill the space in full screen. */
  tall: boolean;
}

export function RunPanel({ version, shape, run, state, split, expectedOutput, pace, shown, tall }: Props) {
  const { step, status, condition } = state;
  const { name, text, rule } = VERSIONS[version];
  const look = LOOK[version];
  const tone = split && TONE[split.kind];
  const sorting = sorts(shape);
  const value = sorting ? state.round : show(state.answer);
  const done = status === "finished" || status === "error";
  const right = state.output.trim() === expectedOutput.trim() && status !== "error";
  const blamed = split && condition && split.expression === condition.expression;

  return (
    <section
      aria-label={name}
      className={`min-w-0 flex-col rounded-md border border-t-4 border-x-line border-b-line bg-ground ${look.top} ${shown ? "flex" : "hidden lg:flex"}`}
    >
      <header className="flex items-start justify-between gap-3 px-4 pt-2.5">
        <div className="min-w-0">
          <h3 className={`text-[16px] leading-tight font-semibold ${text}`}>{name}</h3>
          <p className="truncate text-[13px] text-soft">{look.from}</p>
        </div>
        <p
          className={`shrink-0 rounded border px-2 py-0.5 text-[13px] ${
            status === "error"
              ? "border-error text-error"
              : status === "running"
                ? `${rule} text-ink`
                : "border-line text-soft"
          }`}
        >
          {STATUS[status]}
        </p>
      </header>

      <Cells version={version} state={state} split={split} shape={shape} pace={pace} />

      <div className="grid grid-cols-[minmax(0,2fr)_minmax(0,3fr)] gap-2 px-4">
        <div className="rounded-md bg-raised px-2.5 py-1.5">
          <p className="truncate text-[13px] text-soft">
            {sorting ? "Round" : "Answer"}
            {!sorting && /^[a-z_]\w*$/i.test(run.answer ?? "") && <> (<code className="font-mono">{run.answer}</code>)</>}
          </p>
          <p className="flex items-baseline gap-2 overflow-hidden font-mono">
            <motion.span
              key={`${value}-${state.was}`}
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: pace }}
              className={`leading-tight ${String(value ?? "").length > 6 ? "text-base" : "text-2xl"} ${tone && !sorting ? tone.text : ""}`}
            >
              {value ?? "–"}
            </motion.span>
            {state.was !== null && state.was !== state.answer && (
              <span className="text-[13px] text-soft">was {show(state.was)}</span>
            )}
          </p>
        </div>
        <div className={`rounded-md border px-2.5 py-1.5 ${blamed ? tone!.box : "border-transparent bg-raised"}`}>
          <p className="truncate text-[13px] text-soft">
            Condition{" "}
            {condition && <code className="font-mono text-ink">{condition.expression}</code>}
          </p>
          <p className="flex items-center gap-2 truncate font-mono text-[15px] leading-7">
            {condition ? (
              <>
                {compared(condition)}
                <span className={`flex items-center gap-1 font-sans ${condition.result ? "text-ink" : "text-soft"}`}>
                  {condition.result ? <Check size={14} aria-hidden /> : <X size={14} aria-hidden />}
                  {truth(condition.result)}
                </span>
              </>
            ) : (
              <span className="font-sans text-soft">None yet</span>
            )}
          </p>
        </div>
      </div>

      <p className="flex min-h-9 flex-wrap items-center gap-x-4 px-4 py-1.5 font-mono text-[13px]">
        {state.others.map(({ name: variable, value, was }) => (
          <span key={variable}>
            <span className="text-soft">{variable} =</span> {show(value) ?? "not set"}
            {was !== null && was !== value && <span className="text-soft"> (was {show(was)})</span>}
          </span>
        ))}
      </p>

      <Listing source={run.source} line={step.line} look={look.line} split={split} faded={!state.moved} tall={tall} />

      <footer className="mt-auto border-t border-line px-4 py-2">
        <p className={`truncate text-[14px] ${step.error ? "text-error" : ""}`} title={action(step)}>
          {action(step)}
        </p>
        <p className="flex items-center gap-2 text-[14px]">
          <span className="text-soft">Output</span>
          <code className="truncate font-mono">{state.output.trim() || (done ? "nothing" : "–")}</code>
          {done && version !== "expected" && (
            <span className={`flex items-center gap-1 ${right ? "text-soft" : (tone?.text ?? "text-error")}`}>
              {right ? <Check size={14} aria-hidden /> : <X size={14} aria-hidden />}
              {right ? "Matches" : `Expected ${expectedOutput.trim()}`}
            </span>
          )}
        </p>
      </footer>
    </section>
  );
}

function Cells({
  version,
  state,
  split,
  shape,
  pace,
}: {
  version: Version;
  state: PanelState;
  split: Split | null;
  shape: Shape;
  pace: number;
}) {
  const { array, active, read, skipped, outside, pointer, pointers } = state;
  const strip = useRef<HTMLDivElement>(null);
  const look = LOOK[version];
  const tone = split ? TONE[split.kind] : null;
  const beyond = active.get(array.length) === "invalid";

  // A long array scrolls inside its own strip, so the page never moves.
  useEffect(() => {
    const box = strip.current;
    const cell = box?.children[Math.min(pointer ?? 0, array.length)] as HTMLElement | undefined;
    if (box && cell) box.scrollLeft = cell.offsetLeft - box.clientWidth / 2 + cell.offsetWidth / 2;
  }, [pointer, array.length]);

  return (
    <div ref={strip} className="slim relative flex overflow-x-auto px-4 pt-2.5 pb-1">
      {[...array, null].map((value, k) => {
        const end = k === array.length;
        const inspected = active.has(k);
        const gone = skipped.has(k);
        const away = outside.has(k) && !inspected;
        const here = pointers.filter(({ at }) => at === k);
        return (
          <div key={k} className={end ? "w-10 shrink-0" : "min-w-13 max-w-18 flex-1 px-0.5"}>
            <div
              data-cell={end ? undefined : gone ? "skipped" : away ? "outside" : inspected ? "active" : read.has(k) ? "read" : "unread"}
              className={`flex h-12 flex-col items-center justify-center rounded-md border-2 font-mono leading-none transition-colors duration-200 ${
                end
                  ? beyond
                    ? "border-dashed border-error text-error"
                    : "border-transparent"
                  : gone
                    ? `border-dashed ${tone ? tone.box : "border-edge text-soft"}`
                    : away
                      ? "border-dashed border-line text-soft opacity-55"
                      : inspected
                      ? look.cell
                      : read.has(k)
                        ? "border-transparent bg-raised"
                        : "border-line text-soft"
              }`}
            >
              {end ? (
                beyond && <span className="font-sans text-[11px]">none</span>
              ) : (
                <>
                  <span className={String(value).length > 5 ? "text-[11px]" : "text-[18px]"}>{value ?? "?"}</span>
                  {gone && (
                    <span className={`mt-1 font-sans text-[11px] ${tone ? tone.text : "text-soft"}`}>
                      {tone ? "skipped" : "not read"}
                    </span>
                  )}
                </>
              )}
            </div>
            <p className="text-center font-mono text-[11px] leading-4 text-soft">{end ? "end" : k}</p>
            <div className={`text-center ${narrows(shape) ? "h-13" : "h-5"}`}>
              {here.map(({ name }) => (
                <motion.span
                  key={name}
                  layoutId={`${version}-${name}`}
                  transition={{ duration: pace, ease: "easeInOut" }}
                  className={`block font-mono text-[13px] leading-4 font-semibold whitespace-nowrap ${look.pointer}`}
                >
                  <span aria-hidden>▲</span> {name}
                </motion.span>
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}

function Listing({
  source,
  line,
  look,
  split,
  faded,
  tall,
}: {
  source: string;
  line: number | null;
  look: string;
  split: Split | null;
  faded: boolean;
  tall: boolean;
}) {
  const box = useRef<HTMLDivElement>(null);
  const lines = source.trimEnd().split("\n");
  useEffect(() => {
    const row = line ? (box.current?.children[line - 1] as HTMLElement | undefined) : undefined;
    if (!box.current) return;
    box.current.scrollTop = row ? row.offsetTop - box.current.clientHeight / 2 + row.offsetHeight / 2 : 0;
  }, [line]);

  return (
    <div
      ref={box}
      // Scrolls with the keyboard too, because long programs do not fit.
      tabIndex={0}
      role="group"
      aria-label="Program"
      className={`slim relative overflow-auto ${tall ? "min-h-[11.2rem] flex-1 basis-0" : "h-[11.2rem] [@media(max-height:820px)]:h-[8.5rem]"} border-t border-line py-1.5 font-mono text-[13px] leading-[1.35rem]`}
    >
      {lines.map((text, index) => {
        const number = index + 1;
        const here = number === line;
        const wrong = split?.line === number;
        const span = wrong ? findSpan(text, split.expression) : null;
        return (
          <div
            key={number}
            aria-current={here ? "step" : undefined}
            className={`flex min-w-max border-l-4 pr-4 ${
              wrong
                ? TONE[split!.kind].line
                : here
                  ? `${look} ${faded ? "opacity-70" : ""}`
                  : "border-transparent text-soft"
            }`}
          >
            <span className="w-8 shrink-0 pr-3 text-right text-soft select-none">{number}</span>
            <code className="whitespace-pre">
              {span ? (
                <>
                  {text.slice(0, span[0])}
                  <mark className={`bg-transparent text-ink ${TONE[split!.kind].mark}`}>
                    {text.slice(...span)}
                  </mark>
                  {text.slice(span[1])}
                </>
              ) : (
                text || " "
              )}
            </code>
          </div>
        );
      })}
    </div>
  );
}
