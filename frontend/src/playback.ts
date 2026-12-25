import { useCallback, useEffect, useState } from "react";
import { VERSIONS } from "./content";
import { FAMILIES, narrows, sorts } from "./families";
import { showInput } from "./parseInput";
import type { Condition, Frame, Replay, Shape, Split, Step, Version } from "./types";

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
  /** Outside the range that binary search is still looking at. */
  outside: Set<number>;
  pointer: number | null;
  /** Every variable that points into the array now. */
  pointers: { name: string; at: number }[];
  /** Sorting only: the round of the outer loop. */
  round: number | null;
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

/** Whether a run goes from the last element to the first. */
function goesBackwards(steps: Step[], read: number[]): boolean {
  if (read.length > 1) return read[0]! > read.at(-1)!;
  // It stopped after one element, so only the check of its loop, such as "i >= 0", can tell.
  const check = steps.find((step) => step.loops.length && step.condition)?.condition;
  return check?.comparisons[0]?.operator.startsWith(">") ?? false;
}

export function panelAt(replay: Replay, version: Version, index: number, shape: Shape = "scan"): PanelState {
  const frame = replay.frames[index]!;
  const { result, answer: name, index: loop, pointers: names, range } = replay.runs[version];
  const { steps } = result;
  const step = steps[frame.steps[version]]!;
  const array = "a";
  const moved = frame.moved.includes(version);
  const past = steps.slice(0, step.step + 1);
  const last = steps.length - 1;
  const lastInLoop = steps.reduce((found, s) => (s.loops.length ? s.step : found), -1);
  const left = lastInLoop >= 0 && step.step >= lastInLoop;
  const pointers = names.flatMap((variable) => {
    const at = step.variables[variable];
    return typeof at === "number" ? [{ name: variable, at }] : [];
  });
  const pointer = (loop && names.includes(loop) ? step.variables[loop] : pointers.at(-1)?.at) ?? null;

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
  // A search may stop at a match, and halving and sorting do not visit every place in order.
  const everRead = readsOf(steps, array);
  const wentThrough =
    FAMILIES[shape].readsAll || steps[lastInLoop]?.condition?.result === false;
  const skipped = new Set<number>();
  const backwards = goesBackwards(steps, [...everRead]);
  step.arrays[array]?.forEach((_, k) => {
    if (!FAMILIES[shape].inOrder) return;
    const past = wentThrough && (left || status === "finished" || status === "error");
    if (!everRead.has(k) && (past || (pointer !== null && (backwards ? pointer < k : pointer > k)))) skipped.add(k);
  });

  const outside = new Set<number>();
  const [low, high] = range.map((variable) => step.variables[variable]);
  if (typeof low === "number" && typeof high === "number") {
    step.arrays[array]?.forEach((_, k) => (k < low || k > high) && outside.add(k));
  }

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
    outside,
    pointer,
    pointers,
    // The loop that prints the array is not a round.
    round:
      sorts(shape)
        ? (past.reduce<number | null>((found, s) => (s.loops.length > 1 ? s.loops[0]!.iteration : found), null))
        : null,
    answer: frame.answers[version],
    was: name ? change(name) : null,
    others: Object.entries(step.variables)
      .filter(([variable]) => variable !== name)
      .map(([variable, value]) => ({ name: variable, value, was: change(variable) })),
    condition: past.reduce<Condition | null>((found, s) => s.condition ?? found, null),
    output: result.output.slice(0, step.output_length),
  };
}

/** INT_MIN is easier to read by its name. */
export const shown = (value: number | null) => (value === -(2 ** 31) ? "INT_MIN" : value);

export const truth = (value: boolean) => (value ? "true" : "false");

/** Such as "3 < 3", with the numbers that were compared. */
export const compared = (condition: Condition) =>
  condition.comparisons.map((c) => `${shown(c.left)} ${c.operator} ${shown(c.right)}`).join(", ");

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
    if (change.before === null) return `${name} starts at ${shown(change.after)}.`;
    return change.before === change.after
      ? `${name} stays ${shown(change.after)}.`
      : `${name} goes from ${shown(change.before)} to ${shown(change.after)}.`;
  }
  return step.expression ?? step.operation;
}

/** One line that says what this moment is about. */
export function headline(replay: Replay, index: number, shape: Shape = "scan"): string {
  const { event, element, round }: Frame = replay.frames[index]!;
  const setup = !replay.frames.slice(0, index + 1).some((frame) => frame.event === "check");
  const here = element !== null ? `a[${element}]` : round !== null ? `round ${round}` : null;
  switch (event) {
    case "start":
      return `All three are ready to run on ${showInput(replay.input)}.`;
    case "check":
      if (sorts(shape)) return here ? `Should ${here} go on?` : "Is the sorting done?";
      return here ? `Should the loop go on to ${here}?` : "Is there anything left to read?";
    case "compare":
      if (element !== null) return `Comparing a[${element}]`;
      return round !== null ? `Comparing in round ${round}` : "Checking a condition";
    case "update":
      if (setup) return "Choosing a starting value";
      if (sorts(shape)) return round !== null ? `Changing the array in round ${round}` : "Changing the array";
      if (FAMILIES[shape].result === "position") return here ? `Setting the answer at ${here}` : "Setting the answer";
      return here ? `Updating the answer at ${here}` : "Updating the answer";
    case "advance":
      if (narrows(shape)) return setup ? "Setting the search range" : "Making the search range smaller";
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
