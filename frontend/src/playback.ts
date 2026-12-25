import { useCallback, useEffect, useState } from "react";
import { VERSIONS } from "./content";
import type { Condition, Frame, Replay, Split, Step, Version } from "./types";

export const ORDER: Version[] = ["expected", "intended", "code"];
export const SPEEDS = [0.5, 1, 1.5, 2];
/** How long one moment stays at normal speed, in milliseconds. */
export const HOLD = 1100;

export type Status = "ready" | "running" | "waiting" | "left" | "finished" | "error";
export const STATUS: Record<Status, string> = {
  ready: "Ready",
  running: "Running",
  waiting: "Waiting",
  left: "Left the loop",
  finished: "Finished",
  error: "Stopped with an error",
};

/** Everything one panel shows at one moment. It comes only from the recorded step. */
export interface PanelState {
  step: Step;
  moved: boolean;
  status: Status;
  array: (number | null)[];
  active: Map<number, "read" | "write" | "invalid">;
  read: Set<number>;
  skipped: Set<number>;
  pointer: number | null;
  answer: number | null;
  /** The answer before this step, if this step changed it. */
  was: number | null;
  others: { name: string; value: number | null; was: number | null }[];
  condition: Condition | null;
  output: string;
}

const readsOf = (steps: Step[], array: string) =>
  new Set(
    steps.flatMap((step) =>
      step.active_indices.filter((x) => x.array === array && x.access === "read").map((x) => x.index),
    ),
  );

export function panelAt(replay: Replay, version: Version, index: number): PanelState {
  const frame = replay.frames[index]!;
  const { result, answer: name, index: loop } = replay.runs[version];
  const { steps } = result;
  const step = steps[frame.steps[version]]!;
  const array = Object.keys(replay.input)[0]!;
  const moved = frame.moved.includes(version);
  const past = steps.slice(0, step.step + 1);
  const last = steps.length - 1;
  const lastInLoop = steps.reduce((found, s) => (s.loops.length ? s.step : found), -1);
  const left = lastInLoop >= 0 && step.step >= lastInLoop;
  const pointer = loop ? (step.variables[loop] ?? null) : null;

  const status: Status = step.error
    ? "error"
    : step.step === last
      ? "finished"
      : left
        ? "left"
        : index === 0
          ? "ready"
          : moved
            ? "running"
            : "waiting";

  // Skipped means never read in the whole run, shown once this version has gone past it.
  const everRead = readsOf(steps, array);
  const skipped = new Set<number>();
  step.arrays[array]?.forEach((_, k) => {
    const gone = left || status === "finished" || status === "error" || (pointer !== null && pointer > k);
    if (!everRead.has(k) && gone) skipped.add(k);
  });

  const change = (variable: string) =>
    moved ? (step.changes.find((c) => c.name === variable && c.index === null)?.before ?? null) : null;

  return {
    step,
    moved,
    status,
    array: step.arrays[array] ?? [],
    active: new Map(
      moved || step.error
        ? step.active_indices.filter((x) => x.array === array).map((x) => [x.index, x.access])
        : [],
    ),
    read: readsOf(past, array),
    skipped,
    pointer,
    answer: frame.answers[version],
    was: name ? change(name) : null,
    others: Object.entries(step.variables)
      .filter(([variable]) => variable !== name)
      .map(([variable, value]) => ({ name: variable, value, was: change(variable) })),
    condition: past.reduce<Condition | null>((found, s) => s.condition ?? found, null),
    output: result.output.slice(0, step.output_length),
  };
}

export const truth = (value: boolean) => (value ? "true" : "false");

/** Such as "3 < 3", with the numbers that were compared. */
export const compared = (condition: Condition) =>
  condition.comparisons.map((c) => `${c.left} ${c.operator} ${c.right}`).join(", ");

/** What one step did, in a few words. */
export function action(step: Step): string {
  if (step.error) return step.error.message;
  if (step.operation === "start") return "Nothing has run yet.";
  if (step.output !== null) return step.output.trim() ? `Prints ${step.output.trim()}.` : "Prints an empty line.";
  if (step.condition) {
    const { expression, result } = step.condition;
    return `${expression} is ${truth(result)}.`;
  }
  const change = step.changes[0];
  if (change) {
    const name = change.index === null ? change.name : `${change.name}[${change.index}]`;
    if (change.before === null) return `${name} starts at ${change.after}.`;
    return change.before === change.after
      ? `${name} stays ${change.after}.`
      : `${name} goes from ${change.before} to ${change.after}.`;
  }
  return step.expression ?? step.operation;
}

/** One line that says what this moment is about. */
export function headline(replay: Replay, index: number): string {
  const { event, element, round }: Frame = replay.frames[index]!;
  const setup = !replay.frames.slice(0, index + 1).some((frame) => frame.event === "check");
  const here = element !== null ? `a[${element}]` : round !== null ? `round ${round}` : null;
  switch (event) {
    case "start":
      return `All three are ready to run on [${replay.input.a.join(", ")}].`;
    case "check":
      return here ? `Should the loop go on to ${here}?` : "Is there anything left to read?";
    case "compare":
      if (element !== null) return `Comparing a[${element}]`;
      return round !== null ? `Comparing in round ${round}` : "Checking a condition";
    case "update":
      return setup ? "Choosing a starting value" : here ? `Updating the answer at ${here}` : "Updating the answer";
    case "advance":
      return setup ? "Setting the loop index" : "Moving to the next position";
    case "output":
      return "Printing the answer";
    case "error":
      return "A version stops with an error";
    default:
      return "Running the next line";
  }
}

/** Where the difference is, in a few words, for the timeline and the jump button. */
export const splitPlace = (split: Split) =>
  split.kind === "conceptual" ? "in your thinking" : "in your code";

/** The names of the versions, joined for a sentence. */
export const nameOf = (version: Version) => VERSIONS[version].name;

/** Plays a replay. The frame number is the only state, so it can go to any moment. */
export function usePlayback(replay: Replay | null) {
  const [at, setAt] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const last = replay ? replay.frames.length - 1 : 0;
  const index = Math.min(at, last);

  useEffect(() => {
    if (!playing || !replay) return;
    const timer = setTimeout(() => {
      const next = Math.min(index + 1, last);
      setAt(next);
      // Stop where two versions part, so the student has time to read why.
      if (next === last || replay.splits.some((split) => split.frame === next)) setPlaying(false);
    }, HOLD / speed);
    return () => clearTimeout(timer);
  }, [playing, replay, index, last, speed]);

  const goTo = useCallback((frame: number) => {
    setPlaying(false);
    setAt(Math.max(0, frame));
  }, []);
  const play = useCallback(
    (fromStart = false) => {
      if (fromStart || index >= last) setAt(0);
      setPlaying(true);
    },
    [index, last],
  );
  const pause = useCallback(() => setPlaying(false), []);
  return { index, last, playing, speed, setSpeed, goTo, play, pause };
}
