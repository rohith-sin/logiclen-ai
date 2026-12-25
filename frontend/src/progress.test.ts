import { beforeEach, expect, test, vi } from "vitest";
import list from "./fixtures/problems.json";
import type { Attempt, Mistake } from "./progress";
import type { Area, Logic, Problem, Report } from "./types";

const problems = list as unknown as Problem[];
type Store = typeof import("./progress");
let store: Store;

beforeEach(async () => {
  localStorage.clear();
  vi.resetModules();
  store = await import("./progress");
});

let count = 0;
const wrong = (area: Area = "loop", kind: Mistake["kind"] = "implementation"): Mistake => ({ kind, area, cause: `A ${area} mistake.` });
const attempt = (problem: string, day: string, mistakes: Mistake[] = [], more: Partial<Attempt> = {}): Attempt => ({
  id: `x${count++}`, problem, day, at: `${day}T10:00:00.${String(count).padStart(3, "0")}Z`,
  solved: !mistakes.length, explained: !mistakes.some((m) => m.kind === "conceptual"),
  passed: 5, tested: 9, mistakes, ...more,
});
const xp = (attempts: Attempt[]) => store.progressOf(attempts, 5, "2026-12-25").xp;
const achieved = (attempts: Attempt[]) =>
  store.progressOf(attempts, 5, "2026-12-25").achievements.filter((a) => a.day).map((a) => a.id);
const week = (from: number, days: number, problem = "a") =>
  Array.from({ length: days }, (_, i) => attempt(problem, `2026-12-${String(from + i).padStart(2, "0")}`, [wrong()], { explained: false }));

const logic = { comparison: { evidence: "x", status: "stated", expression: "a[i] > max" }, ambiguities: [] } as Logic;
const report = (more: Partial<Report> = {}) =>
  ({ verdict: "correct", findings: [], intended_tally: { passed: 9, tested: 9 }, code_tally: { passed: 9, tested: 9 }, ...more }) as Report;

test("nothing done means nothing shown", () => {
  const empty = store.progressOf([], 5, "2026-12-25");
  expect(empty).toMatchObject({ xp: 0, level: 1, streak: 0, correct: 0, areas: [], open: [], awards: [] });
  expect(empty.achievements.every((a) => a.have === 0 && !a.day)).toBe(true);
});

test("the same report is kept once, also with other spacing or after a reload", async () => {
  const make = (code: string) => store.attemptFrom("largest-element", logic, code, report());
  expect(store.record(make("int x;"), 5)!.awards.map((a) => a.rule)).toEqual(["daily", "explained", "solved"]);
  expect(store.record(make("int x;"), 5)).toBeNull();
  expect(store.record(make("int  x; // the same\n"), 5)).toBeNull();
  vi.resetModules();
  store = await import("./progress");
  expect(store.getAttempts()).toHaveLength(1);
  expect(store.record(store.attemptFrom("largest-element", logic, "int x;", report()), 5)).toBeNull();
  expect(store.record(store.attemptFrom("largest-element", logic, "int y;", report()), 5)!.awards).toEqual([]);
});

test("neither the code nor the explanation is stored", () => {
  const said = { ...logic, comparison: { ...logic.comparison!, evidence: "my secret words" } };
  store.record(store.attemptFrom("largest-element", said, "int secret_code;", report()), 5);
  const stored = Object.values(localStorage).join();
  expect(stored).not.toMatch(/secret|a\[i\]/);
  expect(stored).toContain("largest-element");
});

test("XP follows the rules and repeating the same thing earns nothing", () => {
  expect(xp([attempt("a", "2026-12-25")])).toBe(50 + 20 + 10);
  expect(xp([attempt("a", "2026-12-25"), attempt("a", "2026-12-25")])).toBe(80);
  // A mistake first, then the solution: 30 more, once.
  const comeback = [attempt("a", "2026-12-25", [wrong()]), attempt("a", "2026-12-25")];
  expect(xp(comeback)).toBe(110);
  expect(xp([...comeback, attempt("a", "2026-12-25", [wrong()]), attempt("a", "2026-12-25")])).toBe(110);
  // Explaining correctly counts even while the code is wrong.
  expect(xp([attempt("a", "2026-12-25", [wrong()])])).toBe(30);
  expect(xp([attempt("a", "2026-12-25", [wrong("start", "conceptual")])])).toBe(10);
});

test("streaks count calendar days, across months, and end after a missed day", () => {
  const streak = (days: string[], today: string) =>
    store.progressOf(days.map((day) => attempt("a", day)), 5, today).streak;
  expect(streak(["2026-12-24", "2026-12-25"], "2026-12-25")).toBe(2);
  expect(streak(["2026-12-23", "2026-12-24"], "2026-12-25")).toBe(2); // today is not over
  expect(streak(["2026-12-22", "2026-12-23"], "2026-12-25")).toBe(0);
  expect(streak(["2026-11-30", "2026-12-01"], "2026-12-01")).toBe(2);
  expect(xp(week(1, 6))).toBe(60);
  expect(xp(week(1, 7))).toBe(170);
  expect(xp(week(1, 14))).toBe(340);
  expect(xp([...week(1, 6), ...week(8, 1)])).toBe(70); // a gap starts again
});

test("achievements need the real thing", () => {
  const D = "2026-12-25";
  expect(achieved([attempt("a", D, [wrong("comparison")])])).toEqual([]);
  expect(achieved([attempt("a", D)])).toEqual(["first"]);
  expect(achieved([attempt("a", D, [wrong("comparison")]), attempt("a", D)])).toEqual(["first"]);
  expect(achieved([attempt("a", D, [wrong("loop")]), attempt("a", D)])).toEqual(["first", "boundary"]);
  const fixed = ["a", "b", "c"].flatMap((p) => [attempt(p, D, [wrong("update")]), attempt(p, D)]);
  expect(achieved(fixed.slice(0, 5))).toEqual(["first"]);
  expect(achieved(fixed)).toEqual(["first", "hunter"]);
  expect(achieved([...[1, 2, 3].map(() => attempt("a", D, [wrong("update")])), attempt("a", D)])).toEqual(["first", "comeback"]);
  expect(achieved(["a", "b", "c", "d"].map((p) => attempt(p, D)))).toEqual(["first"]);
  expect(achieved(["a", "b", "c", "d", "e"].map((p) => attempt(p, D)))).toEqual(["first", "logic"]);
  expect(achieved(week(1, 7))).toEqual(["learner"]);
});

test("mistakes are counted by area, and repeated reasons need two", () => {
  const idea = (title: string) => ({ ...wrong(), idea: title });
  const done = store.progressOf(
    [attempt("a", "2026-12-24", [wrong("start", "conceptual"), idea("Where the loop ends")]), attempt("b", "2026-12-25", [idea("Where the loop ends")])],
    5, "2026-12-25",
  );
  expect(done.areas[0]).toEqual({ area: "loop", count: 2, inThinking: 0, inCode: 2 });
  expect(done.areas[1]).toEqual({ area: "start", count: 1, inThinking: 1, inCode: 0 });
  expect(done.repeated).toEqual([{ title: "Where the loop ends", count: 2 }]);
  expect(done.open.map((a) => a.problem)).toEqual(["b", "a"]);
});

test("advice comes from what happened", () => {
  const next = (attempts: Attempt[]) => store.advise(store.progressOf(attempts, 5, "2026-12-25"), problems)!;
  const D = "2026-12-25";
  expect(next([])).toMatchObject({ problem: { id: "largest-element" }, retry: false });
  const missed = attempt("bubble-sort", D, [wrong("update")]);
  expect(next([missed])).toMatchObject({ problem: { id: "bubble-sort" }, retry: true });
  expect(next([missed]).reason).toContain("A update mistake.");
  expect(next([missed, attempt("bubble-sort", D)])).toMatchObject({ problem: { id: "second-largest" } });
  const all = problems.map(({ id }) => attempt(id, D));
  expect(next(all)).toMatchObject({ problem: { id: problems[0]!.id }, retry: true });
});

test("a likely reason is added to its own attempt, and an unsure one is not", () => {
  const found = report({ verdict: "implementation", findings: [{ kind: "implementation", explanation: { area: "loop", cause: "Stops early." } }] as never });
  const made = store.attemptFrom("largest-element", logic, "int x;", found);
  store.record(made, 5);
  const ideas = (likely: boolean) => [{ kind: "implementation" as const, likely, suggestions: [{ idea: "loop_end", title: "Where the loop ends", thought: "", question: "", probability: 0.9 }] }];
  store.addIdeas(made.id, ideas(false));
  expect(store.getAttempts()[0]!.mistakes[0]!.idea).toBeUndefined();
  store.addIdeas(made.id, ideas(true));
  expect(store.getAttempts()[0]!.mistakes[0]!.idea).toBe("Where the loop ends");
});

test("damaged or blocked storage never breaks the app", async () => {
  for (const bad of ["{", "null", '{"a":1}', '[null, 3, {"id":"x"}, {"id":"x","problem":"p","at":"t","day":"soon","mistakes":[]}]']) {
    localStorage.setItem("logiclens.progress.v1", bad);
    vi.resetModules();
    store = await import("./progress");
    expect(store.getAttempts()).toEqual([]);
  }
  const blocked = vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
    throw new Error("blocked");
  });
  store.record(store.attemptFrom("largest-element", logic, "int x;", report()), 5);
  expect(store.getAttempts()).toHaveLength(1);
  blocked.mockRestore();
  store.clearProgress();
  expect(store.getAttempts()).toEqual([]);
});
