/**
 * What a guest has done, kept only in this browser.
 *
 * Only finished attempts are stored, without the explanation, the code or any recording. XP,
 * streaks, achievements and recommendations are worked out from that list every time, so nothing
 * can be counted twice and nothing is shown that did not happen.
 */
import type { Area, Finding, LanguageCode, Logic, MistakeIdeas, Problem, Report } from "./types";

export interface Mistake {
  kind: Finding["kind"];
  area: Area;
  cause: string;
  /** The title of a likely reason from Sarvam Prism, if there was one. */
  idea?: string;
}

export interface Attempt {
  /** The same logic and code always give the same id. */
  id: string;
  problem: string;
  at: string;
  /** The student's own calendar day, such as 2026-12-25. */
  day: string;
  solved: boolean;
  explained: boolean;
  passed: number;
  tested: number;
  mistakes: Mistake[];
}

export const AREAS: Record<Area, { name: string; tip: string }> = {
  loop: { name: "Loop boundaries", tip: "Check the first and the last value of the index by hand." },
  start: { name: "Starting values", tip: "Try an input where every value is negative." },
  comparison: { name: "Comparisons", tip: "Say what should happen when both sides are equal." },
  update: { name: "Updates", tip: "Write down every variable before and after the change." },
  output: { name: "Output", tip: "Count how often the print line runs." },
  other: { name: "Other", tip: "Run the smallest failing input step by step." },
};

const KEY = "logiclens.progress.v1";
const LIMIT = 1000;

// Dates

export const dayOf = (date: Date) =>
  `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;

/** Days since 1970 for a calendar day, so that days can be counted without time zones. */
const number = (day: string) => Math.round(Date.parse(`${day}T00:00:00Z`) / 86_400_000);
export const dayBefore = (day: string, back: number) =>
  new Date((number(day) - back) * 86_400_000).toISOString().slice(0, 10);

// Making an attempt from a report

function hash(text: string): string {
  let a = 0xdeadbeef;
  let b = 0x41c6ce57;
  for (const char of text) {
    const code = char.codePointAt(0)!;
    a = Math.imul(a ^ code, 2654435761);
    b = Math.imul(b ^ code, 1597334677);
  }
  return (a >>> 0).toString(36) + (b >>> 0).toString(36);
}

export function attemptFrom(problem: string, logic: Logic, code: string, report: Report, now = new Date()): Attempt {
  const { ambiguities: _, ...steps } = logic;
  const meant = Object.entries(steps)
    .map(([name, step]) => `${name}:${step?.expression?.replace(/\s/g, "") ?? ""}`)
    .sort();
  // Spaces and comments do not make a new attempt.
  const written = code.replace(/\/\/.*|\/\*[\s\S]*?\*\//g, "").replace(/\s/g, "");
  const all = (tally: Report["code_tally"]) => tally !== null && tally.passed === tally.tested;
  return {
    id: hash([problem, ...meant, written].join("\n")),
    problem,
    at: now.toISOString(),
    day: dayOf(now),
    solved: report.verdict === "correct",
    explained: all(report.intended_tally),
    passed: report.code_tally?.passed ?? 0,
    tested: report.code_tally?.tested ?? 0,
    mistakes: report.findings.map(({ kind, explanation }) => ({
      kind,
      area: explanation.area,
      cause: explanation.cause,
    })),
  };
}

// XP

export const RULES = [
  { id: "solved", done: "you solved a new problem", xp: 50, name: "Solve a new problem", detail: "Once for each problem." },
  { id: "fixed", done: "you corrected an earlier mistake", xp: 30, name: "Correct an earlier mistake", detail: "Solve a problem after a mistake on it. Once for each problem." },
  { id: "explained", done: "you explained the logic correctly", xp: 20, name: "Explain the logic correctly", detail: "Your logic passes every test input. Once for each problem." },
  { id: "daily", done: "you practised today", xp: 10, name: "Practise today", detail: "Once a day, for a new attempt." },
  { id: "week", done: "you practised seven days in a row", xp: 100, name: "Practise seven days in a row", detail: "For every seven days." },
] as const;
export type RuleId = (typeof RULES)[number]["id"];

export interface Award {
  rule: RuleId;
  xp: number;
  day: string;
  problem?: string;
}

export const LEVEL_XP = 100;

function awardsOf(attempts: Attempt[]): Award[] {
  const awards: Award[] = [];
  const seen = new Set<string>();
  const give = (rule: RuleId, day: string, problem?: string) => {
    const key = `${rule}:${problem ?? day}`;
    if (seen.has(key)) return;
    seen.add(key);
    awards.push({ rule, xp: RULES.find(({ id }) => id === rule)!.xp, day, problem });
  };
  const missed = new Set<string>();
  let run = 0;
  let last: string | null = null;
  for (const { problem, day, solved, explained, mistakes } of attempts) {
    if (day !== last) {
      run = last !== null && number(day) === number(last) + 1 ? run + 1 : 1;
      last = day;
      give("daily", day);
      if (run % 7 === 0) give("week", day);
    }
    if (explained) give("explained", day, problem);
    if (solved) {
      give("solved", day, problem);
      if (missed.has(problem)) give("fixed", day, problem);
    }
    if (mistakes.length) missed.add(problem);
  }
  return awards;
}

// Achievements

export interface Achievement {
  id: string;
  name: string;
  goal: string;
  have: number;
  need: number;
  /** The day it was reached. */
  day: string | null;
}

function achievementsOf(attempts: Attempt[], problems: number): Achievement[] {
  const days = new Map<string, string[]>();
  const reach = (id: string, day: string) => days.set(id, [...(days.get(id) ?? []), day]);
  const once = new Set<string>();
  const first = (key: string) => !once.has(key) && Boolean(once.add(key));
  const before = new Map<string, Attempt[]>();
  let run = 0;
  let longest = 0;
  let last: string | null = null;
  for (const attempt of attempts) {
    const { problem, day, solved, explained } = attempt;
    const earlier = before.get(problem) ?? [];
    const wrong = earlier.filter((old) => old.mistakes.length);
    if (day !== last) {
      run = last !== null && number(day) === number(last) + 1 ? run + 1 : 1;
      last = day;
      if (run > longest) {
        longest = run;
        reach("days", day);
      }
    }
    if (explained && first(`explained:${problem}`)) reach("logic", day);
    if (solved) {
      if (first(`solved:${problem}`)) reach("solved", day);
      const had = (test: (mistake: Mistake) => boolean) => wrong.some((old) => old.mistakes.some(test));
      if (had((m) => m.kind === "implementation") && first(`bug:${problem}`)) reach("bugs", day);
      if (had((m) => m.area === "loop") && first(`loop:${problem}`)) reach("loop", day);
      if (wrong.length >= 3 && first(`back:${problem}`)) reach("comeback", day);
    }
    before.set(problem, [...earlier, attempt]);
  }
  // It was every problem when there were five. New problems must not take it away again.
  const masters = Math.max(Math.min(problems, 5), 1);
  const make = (id: string, count: string, name: string, goal: string, need: number): Achievement => {
    const got = days.get(count) ?? [];
    return { id, name, goal, need, have: Math.min(got.length, need), day: got[need - 1] ?? null };
  };
  return [
    make("first", "solved", "First Solution", "Solve any problem, with your logic and your code both passing.", 1),
    make("hunter", "bugs", "Bug Hunter", "Fix a mistake in your code on three problems.", 3),
    make("boundary", "loop", "Boundary Breaker", "Fix a mistake in a loop boundary.", 1),
    make("logic", "logic", "Logic Master", `Explain the logic of ${masters} problems correctly.`, masters),
    make("comeback", "comeback", "Comeback", "Solve a problem after three wrong attempts on it.", 1),
    make("learner", "days", "Consistent Learner", "Practise seven days in a row.", 7),
  ];
}

// Everything the pages show

export interface AreaCount {
  area: Area;
  count: number;
  inThinking: number;
  inCode: number;
}

export interface Advice {
  problem: Problem;
  reason: string;
  retry: boolean;
}

export interface Progress {
  attempts: Attempt[];
  xp: number;
  level: number;
  /** XP since this level began. */
  levelXp: number;
  awards: Award[];
  achievements: Achievement[];
  solved: Set<string>;
  explained: Set<string>;
  correct: number;
  streak: number;
  areas: AreaCount[];
  /** Likely reasons that came up more than once. */
  repeated: { title: string; count: number }[];
  /** Problems whose latest attempt still had a mistake, newest first. */
  open: Attempt[];
}

export function progressOf(attempts: Attempt[], problems: number, today = dayOf(new Date())): Progress {
  const awards = awardsOf(attempts);
  const xp = awards.reduce((sum, award) => sum + award.xp, 0);
  const practised = new Set(attempts.map(({ day }) => day));
  let streak = 0;
  // Today still counts as open, so a streak ends only after a whole missed day.
  let day = practised.has(today) ? today : dayBefore(today, 1);
  while (practised.has(day)) {
    streak++;
    day = dayBefore(day, 1);
  }
  const areas = new Map<Area, AreaCount>();
  const ideas = new Map<string, number>();
  for (const { kind, area, idea } of attempts.flatMap(({ mistakes }) => mistakes)) {
    const entry = areas.get(area) ?? { area, count: 0, inThinking: 0, inCode: 0 };
    entry.count++;
    entry[kind === "conceptual" ? "inThinking" : "inCode"]++;
    areas.set(area, entry);
    if (idea) ideas.set(idea, (ideas.get(idea) ?? 0) + 1);
  }
  const latest = new Map(attempts.map((attempt) => [attempt.problem, attempt]));
  return {
    attempts,
    xp,
    level: Math.floor(xp / LEVEL_XP) + 1,
    levelXp: xp % LEVEL_XP,
    awards,
    achievements: achievementsOf(attempts, problems),
    solved: new Set(attempts.filter(({ solved }) => solved).map(({ problem }) => problem)),
    explained: new Set(attempts.filter(({ explained }) => explained).map(({ problem }) => problem)),
    correct: attempts.filter(({ solved }) => solved).length,
    streak,
    areas: [...areas.values()].sort((a, b) => b.count - a.count),
    repeated: [...ideas].filter(([, count]) => count > 1).sort((a, b) => b[1] - a[1]).map(([title, count]) => ({ title, count })),
    open: [...latest.values()].filter(({ solved }) => !solved).sort((a, b) => b.at.localeCompare(a.at)),
  };
}

const LEVELS = ["Easy", "Medium", "Hard"];

/** Easier problems first. Problems of the same difficulty keep their order. */
export const byDifficulty = (a: Problem, b: Problem) => LEVELS.indexOf(a.difficulty) - LEVELS.indexOf(b.difficulty);

/** What to do next, from what really happened. */
export function advise({ attempts, open, solved, areas }: Progress, problems: Problem[]): Advice | null {
  const find = (id: string | undefined) => problems.find((problem) => problem.id === id);
  const unfinished = find(open[0]?.problem);
  if (unfinished) {
    return { problem: unfinished, retry: true, reason: `Your last attempt had this mistake: ${open[0]!.mistakes[0]?.cause ?? "a different result."}` };
  }
  const left = problems.filter(({ id }) => !solved.has(id));
  const area = areas.find((entry) => entry.area !== "other")?.area;
  const practice = area && left.find(({ practises }) => practises.includes(area));
  if (practice) {
    return { problem: practice, retry: false, reason: `It is good practice for ${AREAS[area].name.toLowerCase()}, your most frequent mistake.` };
  }
  const [easiest] = [...left].sort(byDifficulty);
  if (easiest) {
    return { problem: easiest, retry: false, reason: attempts.length ? "You have not solved this one yet." : "A good first problem." };
  }
  const latest = new Map(attempts.map(({ problem, at }) => [problem, at]));
  const oldest = find([...latest].sort((a, b) => a[1].localeCompare(b[1]))[0]?.[0]);
  return oldest ? { problem: oldest, retry: true, reason: "You have solved every problem. This one was the longest ago." } : null;
}

// Storage

const isAttempt = (value: any): value is Attempt =>
  value !== null &&
  typeof value === "object" &&
  ["id", "problem", "at"].every((key) => typeof value[key] === "string") &&
  /^\d{4}-\d\d-\d\d$/.test(value.day) &&
  Array.isArray(value.mistakes) &&
  value.mistakes.every((m: any) => m && m.area in AREAS && typeof m.cause === "string");

let attempts: Attempt[] | null = null;
const listeners = new Set<() => void>();

function read(): Attempt[] {
  try {
    const stored = JSON.parse(localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(stored) ? stored.filter(isAttempt) : [];
  } catch {
    return []; // private windows can refuse storage, and files can be damaged
  }
}

function write(next: Attempt[]) {
  attempts = next;
  try {
    localStorage.setItem(KEY, JSON.stringify(next));
  } catch {
    // The progress is then kept until this page is closed.
  }
  listeners.forEach((listener) => listener());
}

export const getAttempts = () => (attempts ??= read());

export function subscribe(listener: () => void) {
  const other = (event: StorageEvent) => {
    if (event.key !== KEY && event.key !== null) return;
    attempts = read(); // changed in another tab
    listener();
  };
  listeners.add(listener);
  window.addEventListener("storage", other);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", other);
  };
}

export interface Gain {
  awards: Award[];
  achievements: Achievement[];
}

/** Keep a finished attempt. Returns what it earned, or null if it was already there. */
export function record(attempt: Attempt, problems: number): Gain | null {
  const old = getAttempts();
  if (old.some(({ id }) => id === attempt.id)) return null;
  const next = [...old, attempt].slice(-LIMIT);
  const [before, after] = [progressOf(old, problems), progressOf(next, problems)];
  write(next);
  return {
    awards: after.awards.slice(before.awards.length),
    achievements: after.achievements.filter(({ day }, index) => day && !before.achievements[index]!.day),
  };
}

/** Add the likely reasons, which arrive after the report. */
export function addIdeas(id: string, ideas: MistakeIdeas[]) {
  const titles = new Map(
    ideas.filter(({ likely }) => likely).map(({ kind, suggestions }) => [kind, suggestions[0]?.title]),
  );
  if (!titles.size) return;
  write(
    getAttempts().map((attempt) =>
      attempt.id === id
        ? { ...attempt, mistakes: attempt.mistakes.map((m) => ({ ...m, idea: titles.get(m.kind) ?? m.idea })) }
        : attempt,
    ),
  );
}

export const clearProgress = () => write([]);

// Choices

export interface Choices {
  speak: LanguageCode | "";
  hear: LanguageCode;
}

const CHOICES = "logiclens.choices.v1";

export function getChoices(): Choices {
  const standard: Choices = { speak: "te-IN", hear: "te-IN" };
  try {
    return { ...standard, ...JSON.parse(localStorage.getItem(CHOICES) ?? "{}") };
  } catch {
    return standard;
  }
}

export function setChoices(change: Partial<Choices>) {
  try {
    localStorage.setItem(CHOICES, JSON.stringify({ ...getChoices(), ...change }));
  } catch {
    // Nothing to do: the standard choices are used next time.
  }
}
