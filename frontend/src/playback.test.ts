import { expect, test } from "vitest";
import fixtures from "./fixtures/replays.json";
import { headline, ORDER, panelAt } from "./playback";
import type { Replay, Shape } from "./types";

// Real answers of the backend. A backend test checks that they are up to date.
const replays = fixtures as unknown as Record<keyof typeof fixtures, Replay>;
const SHAPES: Record<string, Shape> = {
  "linear-search": "find",
  "last-occurrence": "find",
  "binary-search": "halving",
  "bubble-sort": "sort",
  "sum-of-array": "collect",
  "count-even": "collect",
};
const final = (replay: Replay) => replay.frames.length - 1;

test("the example shows the skipped element and the condition behind it", () => {
  const replay = replays.example;
  const at = replay.splits[0]!.frame;
  const code = panelAt(replay, "code", at);
  expect(code.status).toBe("left");
  expect([...code.skipped]).toEqual([3]);
  expect(code.answer).toBe(5);
  expect(code.pointer).toBe(3);
  expect(code.condition).toMatchObject({ expression: "i < n - 1", result: false });
  for (const version of ["expected", "intended"] as const) {
    const panel = panelAt(replay, version, at);
    expect(panel).toMatchObject({ answer: 9, was: 5, status: "running" });
    expect(panel.skipped.size).toBe(0);
  }
});

test("versions that finish early stay on show while the others go on", () => {
  const replay = replays.error;
  const at = replay.splits[0]!.frame;
  expect(panelAt(replay, "code", at).status).toBe("error");
  expect(panelAt(replay, "code", at).active.get(1)).toBe("invalid");
  expect(at).toBeLessThan(final(replay));
  const end = panelAt(replay, "code", final(replay));
  expect(end.status).toBe("error");
  expect(end.answer).toBe(7);
  expect(panelAt(replay, "expected", final(replay)).output).toBe("7");
});

test("no element is called skipped when a version reads all of them", () => {
  for (const replay of [replays.same, replays.backwards]) {
    expect(replay.splits).toEqual([]);
    replay.frames.forEach((_, index) => {
      for (const version of ORDER) expect(panelAt(replay, version, index).skipped.size).toBe(0);
    });
  }
  // Read from the right, so rounds are matched and not elements.
  expect(replays.backwards.frames.some((_, i) => headline(replays.backwards, i).includes("round 1"))).toBe(true);
});

test("negative numbers and a wrong starting value", () => {
  const replay = replays.thinking;
  const end = final(replay);
  expect(panelAt(replay, "expected", end).output).toBe("-4");
  expect(panelAt(replay, "intended", end).output).toBe("0");
  expect([...panelAt(replay, "intended", end).skipped]).toEqual([0]);
});

test("every moment gives the same panel whichever way it was reached", () => {
  for (const [name, replay] of Object.entries(replays)) {
    const shape = SHAPES[name];
    const forward = replay.frames.map((_, i) => ORDER.map((v) => panelAt(replay, v, i, shape)));
    const backward = replay.frames.map((_, i) => i).reverse().map((i) => ORDER.map((v) => panelAt(replay, v, i, shape)));
    expect(backward.reverse()).toEqual(forward);
    replay.frames.forEach((_, i) => expect(headline(replay, i, shape)).not.toMatch(/undefined|null/));
  }
});

test("a search that stops at a match has not skipped the rest", () => {
  const replay = replays["linear-search"];
  const end = panelAt(replay, "expected", final(replay), "find");
  expect(end.output).toBe("1");
  expect(end.read.has(3)).toBe(false);
  expect(end.skipped.size).toBe(0);
});

test("binary search shows its range, and what is outside it", () => {
  const replay = replays["binary-search"];
  const states = replay.frames.map((_, i) => panelAt(replay, "expected", i, "halving"));
  expect(states.some((s) => s.outside.size === 3)).toBe(true);
  expect(states.every((s) => s.skipped.size === 0)).toBe(true);
  expect(states.at(-2)!.pointers.map((p) => p.name).sort()).toEqual(["high", "low", "mid"]);
  const at = replay.splits[0]!.frame;
  expect(panelAt(replay, "code", at, "halving").status).not.toBe("running");
});

test("sorting counts rounds and not the loop that prints", () => {
  const replay = replays["bubble-sort"];
  const end = panelAt(replay, "expected", final(replay), "sort");
  expect(end.round).toBe(3);
  expect(end.output.trim()).toBe("1 2 4 5");
  expect(end.array).toEqual([1, 2, 4, 5]);
  expect(panelAt(replay, "expected", 0, "sort").array).toEqual([5, 1, 4, 2]);
});

test("a search from the right only skips what it has left behind", () => {
  const replay = replays["last-occurrence"]; // 3 is at 0 and 2 in [3, 1, 3, 7]
  expect(replay.splits).toEqual([]);
  replay.frames.forEach((_, index) => {
    expect(panelAt(replay, "code", index, "find").skipped.size).toBe(0);
  });
  expect(panelAt(replay, "code", final(replay), "find")).toMatchObject({ answer: 2, output: "2" });
});

test("a total grows step by step, and the split shows where it stops growing", () => {
  const replay = replays["sum-of-array"]; // the code replaces the total
  const at = replay.splits[0]!.frame;
  expect(panelAt(replay, "intended", at, "collect").answer).toBe(11);
  expect(panelAt(replay, "code", at, "collect").answer).toBe(7);
  expect(panelAt(replay, "expected", final(replay), "collect").output).toBe("17");
  expect(panelAt(replay, "code", final(replay), "collect").output.trim()).toBe("5");
});
