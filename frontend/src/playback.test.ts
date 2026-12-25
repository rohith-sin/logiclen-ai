import { expect, test } from "vitest";
import fixtures from "./fixtures/replays.json";
import { headline, ORDER, panelAt } from "./playback";
import type { Replay } from "./types";

// Real answers of the backend. A backend test checks that they are up to date.
const replays = fixtures as unknown as Record<keyof typeof fixtures, Replay>;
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
  for (const replay of Object.values(replays)) {
    const forward = replay.frames.map((_, i) => ORDER.map((v) => panelAt(replay, v, i)));
    const backward = replay.frames.map((_, i) => i).reverse().map((i) => ORDER.map((v) => panelAt(replay, v, i)));
    expect(backward.reverse()).toEqual(forward);
    replay.frames.forEach((_, i) => expect(headline(replay, i)).not.toMatch(/undefined|null/));
  }
});
