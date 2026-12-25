import { MotionConfig } from "framer-motion";
import {
  GitFork,
  LoaderCircle,
  Maximize2,
  Minimize2,
  Pause,
  Play,
  RotateCcw,
  SkipBack,
  SkipForward,
} from "lucide-react";
import { useCallback, useEffect, useRef, useState, type KeyboardEvent } from "react";
import { VERSIONS } from "../content";
import { fieldsOf, parseFields, showInput, type Fields } from "../parseInput";
import { HOLD, headline, ORDER, panelAt, shown as named, SPEEDS, splitPlace, usePlayback } from "../playback";
import type { Finding, Input, Problem, Replay, Shape, Version } from "../types";
import { InputFields } from "./InputFields";
import { RunPanel, TONE } from "./RunPanel";

const SHORT: Record<Version, string> = { expected: "Expected", intended: "Thinking", code: "Code" };
const SHORTCUTS = [
  ["Space", "play or pause"],
  ["← →", "one step"],
  ["Home", "restart"],
  ["D", "jump to the difference"],
  ["F", "full screen"],
];

interface Props {
  problem: Problem;
  testInput: Input;
  findings: Finding[];
  load: (input: Input) => Promise<Replay>;
  /** Raise this number to scroll here and play from the start. */
  watch: number;
}

interface Choice {
  id: string;
  label: string;
  input: Input;
}

export function Visualiser({ problem, testInput, findings, load, watch }: Props) {
  const choices: Choice[] = [
    { id: "test", label: "Your test input", input: testInput },
    ...findings.map((finding) => ({
      id: finding.kind,
      label:
        findings.length === 1
          ? "Simplest failing input"
          : finding.kind === "conceptual"
            ? "Found for your thinking"
            : "Found for your code",
      input: finding.input,
    })),
  ];
  const [choice, setChoice] = useState<Choice>(choices[0]!);
  const [replay, setReplay] = useState<Replay | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [custom, setCustom] = useState<Fields>({});
  const [note, setNote] = useState("");
  const [shown, setShown] = useState<Version>("code");
  const [full, setFull] = useState(false);
  const root = useRef<HTMLElement>(null);
  const playButton = useRef<HTMLButtonElement>(null);
  const seen = useRef(new Map<string, Replay>());
  const request = useRef(0);
  const player = usePlayback(replay);
  const { index, last, playing, speed, goTo, play, pause } = player;

  const open = useCallback(
    async (next: Choice): Promise<Replay | null> => {
      const mine = ++request.current;
      const key = showInput(next.input);
      setChoice(next);
      setNote("");
      setError(null);
      goTo(0);
      const known = seen.current.get(key);
      // Old panels are never left under the name of a new input.
      setReplay(known ?? null);
      if (known) return known;
      try {
        const found = await load(next.input);
        seen.current.set(key, found);
        if (mine !== request.current) return null;
        setReplay(found);
        return found;
      } catch (reason) {
        if (mine === request.current) {
          setError(reason instanceof Error ? reason.message : "This input could not be run.");
        }
        return null;
      }
    },
    [goTo, load],
  );

  // Start with the student's own input, if the mistake can be seen on it.
  const started = useRef(false);
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    void open(choices[0]!).then((found) => {
      if (found && !found.splits.length && choices[1]) {
        void open(choices[1]).then(() =>
          setNote("Your own test input gives the right answer, so this one was chosen to show the mistake."),
        );
      }
    });
  });

  const watched = useRef(0);
  useEffect(() => {
    if (!replay || watch === watched.current) return;
    watched.current = watch;
    const still = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    root.current?.scrollIntoView?.({ block: "start", behavior: still ? "auto" : "smooth" });
    playButton.current?.focus({ preventScroll: true });
    play(true);
  }, [watch, replay, play]);

  // On a phone one panel is visible, so show the version that just went wrong.
  const reached = replay?.splits.filter((split) => split.frame <= index) ?? [];
  const split = reached.at(-1) ?? null;
  const here = split?.frame === index;
  const wrong = split?.divergence.other;
  useEffect(() => {
    if (here && wrong) setShown(wrong);
  }, [here, wrong]);

  useEffect(() => {
    const change = () => !document.fullscreenElement && setFull(false);
    document.addEventListener("fullscreenchange", change);
    return () => document.removeEventListener("fullscreenchange", change);
  }, []);
  const toggleFull = () => {
    if (full) {
      if (document.fullscreenElement) void document.exitFullscreen();
      setFull(false);
    } else {
      // Browsers without this feature still get a view that fills the window.
      root.current?.requestFullscreen?.().catch(() => {});
      setFull(true);
    }
  };

  const next = replay?.splits.find((s) => s.frame > index) ?? replay?.splits[0];
  const jump = () => next && goTo(next.frame);
  const toggle = () => (playing ? pause() : play());

  const onKeyDown = (event: KeyboardEvent) => {
    const target = event.target as HTMLElement;
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.key === "Escape" && full && !document.fullscreenElement) return toggleFull();
    if (!replay || target.closest("input:not([type=range])")) return;
    const range = target.matches("input[type=range]"); // it handles its own arrow keys
    const actions: Record<string, (() => void) | false> = {
      " ": !target.closest("button") && toggle,
      ArrowLeft: !range && (() => goTo(index - 1)),
      ArrowRight: !range && (() => goTo(Math.min(index + 1, last))),
      Home: () => goTo(0),
      End: () => goTo(last),
      d: jump,
      f: toggleFull,
    };
    const run = actions[event.key.length === 1 ? event.key.toLowerCase() : event.key];
    if (run) {
      event.preventDefault();
      run();
    }
  };

  const customInput = parseFields(problem, custom);
  const typed = Object.values(custom).some((text) => text.trim());
  const { shape } = problem;
  const pace = Math.min(0.4, (HOLD / 1000 / speed) * 0.45);
  const states = replay && ORDER.map((version) => [version, panelAt(replay, version, index, shape)] as const);
  const expectedOutput = replay?.runs.expected.result.output ?? "";

  return (
    <MotionConfig reducedMotion="user">
      <section
        ref={root}
        aria-labelledby="playback-title"
        onKeyDown={onKeyDown}
        className={
          full
            ? "fixed inset-0 z-50 flex flex-col overflow-y-auto bg-panel p-4 pb-0 sm:p-5 sm:pb-0"
            : "flex scroll-mt-3 flex-col rounded-lg border border-line bg-panel p-4 sm:p-5"
        }
      >
        <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
          <h2 id="playback-title" className="text-xl font-semibold">
            Watch all three run
          </h2>
          <form
            className="flex flex-wrap items-center gap-2"
            onSubmit={(event) => {
              event.preventDefault();
              if (typeof customInput !== "string") {
                void open({ id: "custom", label: "Your custom input", input: customInput });
              }
            }}
          >
            {choices.map((item) => (
              <button
                key={item.id}
                type="button"
                aria-pressed={choice.id === item.id}
                onClick={() => void open(item)}
                className={`btn px-3 py-1.5 text-[14px] ${choice.id === item.id ? "border-ink" : "text-soft"}`}
              >
                {item.label} <code className="max-w-44 truncate font-mono">{showInput(item.input)}</code>
              </button>
            ))}
            <InputFields
              problem={problem}
              label="Custom input"
              small
              chosen={choice.id === "custom"}
              fields={custom}
              placeholder={fieldsOf(problem, (problem.more_examples[0] ?? { input: problem.example }).input)}
              onChange={setCustom}
            />
            <button className="btn px-3 py-1.5 text-[14px]" disabled={typeof customInput === "string"}>
              Run it
            </button>
          </form>
        </div>
        {typed && typeof customInput === "string" && (
          <p className="mt-2 text-right text-[14px] text-warning">{customInput}</p>
        )}

        {error ? (
          <p role="alert" className="mt-4 flex flex-wrap items-center gap-3 text-error">
            {error}
            <button className="btn" onClick={() => void open(choice)}>
              Try again
            </button>
          </p>
        ) : !replay || !states ? (
          <p role="status" className="mt-4 flex min-h-96 items-center justify-center gap-2 text-soft">
            <LoaderCircle size={18} className="animate-spin" aria-hidden /> Running all three on{" "}
            {showInput(choice.input)}…
          </p>
        ) : (
          <>
            <div
              aria-live={playing ? "off" : "polite"}
              className={`my-3 flex min-h-[4.6rem] flex-col justify-center rounded-md border px-4 py-2 transition-colors ${
                split ? TONE[split.kind].box : "border-line"
              }`}
            >
              {split ? (
                <>
                  <p className="flex flex-wrap items-baseline gap-x-3">
                    <strong className={`text-[17px] font-semibold ${TONE[split.kind].text}`}>
                      {split.cause}
                    </strong>
                    <span className="text-[14px] text-soft">
                      {here ? "This is where they part" : "They parted earlier"}, {splitPlace(split)}
                    </span>
                  </p>
                  <p>{split.example}</p>
                </>
              ) : (
                <>
                  <p className="text-[17px] font-semibold">{headline(replay, index, shape)}</p>
                  <p className="text-soft">
                    {index === last && !replay.splits.length
                      ? `All three give the same result on this input.${findings.length ? " Your mistake does not show here, so try the failing input." : ""}`
                      : note || `Now replaying ${showInput(replay.input)}: ${choice.label.toLowerCase()}.`}
                  </p>
                </>
              )}
            </div>

            <div role="group" aria-label="Panel to show" className="mb-3 grid grid-cols-3 gap-2 lg:hidden">
              {states.map(([version, state]) => (
                <button
                  key={version}
                  aria-pressed={shown === version}
                  onClick={() => setShown(version)}
                  className={`rounded-md border-2 px-2 py-1.5 text-left ${shown === version ? `${VERSIONS[version].rule} bg-raised` : "border-line"}`}
                >
                  <span className={`block text-[14px] font-medium ${VERSIONS[version].text}`}>
                    {SHORT[version]}
                  </span>
                  <span className="block truncate text-[13px]">
                    {state.output.trim() ? "prints " : "has "}
                    <span className="font-mono text-[15px]">{state.output.trim() || (named(state.answer) ?? "–")}</span>
                  </span>
                </button>
              ))}
            </div>

            <div className={`grid gap-3 lg:grid-cols-3 ${full ? "flex-1" : ""}`}>
              {states.map(([version, state]) => (
                <RunPanel
                  key={version}
                  version={version}
                  shape={shape}
                  run={replay.runs[version]}
                  state={state}
                  split={reached.find((s) => s.divergence.other === version) ?? null}
                  expectedOutput={expectedOutput}
                  pace={pace}
                  shown={shown === version}
                  tall={full}
                />
              ))}
            </div>

            <div className={`sticky bottom-0 z-10 -mx-4 mt-3 rounded-b-lg border-t border-line bg-panel px-4 pt-2 pb-3 sm:-mx-5 sm:px-5 ${full ? "" : "-mb-4 sm:-mb-5"}`}>
              <Timeline replay={replay} shape={shape} index={index} last={last} onSeek={goTo} />
              <div className="mt-1.5 flex flex-wrap items-center gap-2">
                <button className="btn px-2.5" aria-label="Restart" title="Restart" onClick={() => goTo(0)}>
                  <RotateCcw size={17} aria-hidden />
                </button>
                <button
                  className="btn px-2.5"
                  aria-label="Previous step"
                  title="Previous step"
                  disabled={index === 0}
                  onClick={() => goTo(index - 1)}
                >
                  <SkipBack size={17} aria-hidden />
                </button>
                <button ref={playButton} className="btn btn-main min-w-24" onClick={toggle}>
                  {playing ? (
                    <Pause size={16} fill="currentColor" aria-hidden />
                  ) : (
                    <Play size={16} fill="currentColor" aria-hidden />
                  )}
                  {playing ? "Pause" : "Play"}
                </button>
                <button
                  className="btn px-2.5"
                  aria-label="Next step"
                  title="Next step"
                  disabled={index === last}
                  onClick={() => goTo(index + 1)}
                >
                  <SkipForward size={17} aria-hidden />
                </button>
                <div role="group" aria-label="Speed" className="flex rounded-md border border-line max-sm:order-2 sm:ml-2">
                  {SPEEDS.map((value) => (
                    <button
                      key={value}
                      aria-pressed={speed === value}
                      onClick={() => player.setSpeed(value)}
                      className={`rounded px-2.5 py-2 text-[14px] tabular-nums ${speed === value ? "bg-raised text-ink" : "text-soft hover:text-ink"}`}
                    >
                      {value}x
                    </button>
                  ))}
                </div>
                {next && (
                  <button className="btn max-sm:order-3" aria-label="Jump to the difference" onClick={jump}>
                    <GitFork size={16} className={TONE[next.kind].text} aria-hidden />
                    <span>
                      Jump<span className="max-sm:hidden"> to the difference</span>
                    </span>
                  </button>
                )}
                <p className="ml-auto hidden text-[13px] text-soft min-[1420px]:block">
                  {SHORTCUTS.map(([key, what]) => (
                    <span key={key} className="ml-3">
                      <kbd className="font-sans text-ink">{key}</kbd> {what}
                    </span>
                  ))}
                </p>
                <button
                  className="btn px-2.5 max-[1419px]:ml-auto max-sm:order-1"
                  aria-label={full ? "Leave full screen" : "Full screen"}
                  title={full ? "Leave full screen" : "Full screen"}
                  onClick={toggleFull}
                >
                  {full ? <Minimize2 size={17} aria-hidden /> : <Maximize2 size={17} aria-hidden />}
                </button>
              </div>
            </div>
          </>
        )}
      </section>
    </MotionConfig>
  );
}

function Timeline({
  replay,
  shape,
  index,
  last,
  onSeek,
}: {
  replay: Replay;
  shape: Shape;
  index: number;
  last: number;
  onSeek: (frame: number) => void;
}) {
  return (
    <div className="flex items-center gap-3">
      <div className="relative flex-1">
        <input
          type="range"
          min={0}
          max={last}
          value={index}
          aria-label="Timeline"
          aria-valuetext={`Moment ${index} of ${last}: ${headline(replay, index, shape)}`}
          onChange={(event) => onSeek(Number(event.target.value))}
          className="timeline"
          style={{ "--done": `${(index / Math.max(last, 1)) * 100}%` } as React.CSSProperties}
        />
        {replay.splits.map((split) => (
          <span
            key={split.kind}
            aria-hidden
            title={`They part ${splitPlace(split)}`}
            className={`pointer-events-none absolute top-1/2 h-4 w-1 -translate-x-1/2 -translate-y-1/2 rounded-full ${split.kind === "conceptual" ? "bg-warning" : "bg-error"}`}
            style={{ left: `calc(8px + (100% - 16px) * ${split.frame / Math.max(last, 1)})` }}
          />
        ))}
      </div>
      <span className="w-16 text-right text-[13px] text-soft tabular-nums">
        {index} of {last}
      </span>
    </div>
  );
}
