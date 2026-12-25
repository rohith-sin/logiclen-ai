import { Check, Sparkles, X } from "lucide-react";
import { AREAS, dayBefore, dayOf, LEVEL_XP, RULES, type Attempt, type Gain, type Progress } from "../progress";
import type { Problem } from "../types";

export const titleOf = (problems: Problem[], id: string) =>
  problems.find((problem) => problem.id === id)?.title ?? id;

const FULL = new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", timeZone: "UTC" });
export function dayName(day: string, inside = false): string {
  const today = dayOf(new Date());
  if (day === today) return inside ? "today" : "Today";
  if (day === dayBefore(today, 1)) return inside ? "yesterday" : "Yesterday";
  return FULL.format(new Date(`${day}T00:00:00Z`));
}

/** The level as ten steps of ten XP. */
export function LevelBar({ level, levelXp, xp }: Progress) {
  return (
    <div>
      <p className="flex items-baseline justify-between gap-4">
        <span className="text-xl font-semibold">Level {level}</span>
        <span className="text-soft tabular-nums">{xp} XP</span>
      </p>
      <div
        role="progressbar"
        aria-label={`Progress to level ${level + 1}`}
        aria-valuemin={0}
        aria-valuemax={LEVEL_XP}
        aria-valuenow={levelXp}
        className="mt-2 flex gap-1"
      >
        {Array.from({ length: 10 }, (_, step) => (
          <span key={step} className={`h-2.5 flex-1 rounded-sm ${levelXp >= (step + 1) * 10 ? "bg-thinking" : "bg-raised"}`} />
        ))}
      </div>
      <p className="mt-1.5 text-[13px] text-soft tabular-nums">
        {LEVEL_XP - levelXp} XP to level {level + 1}
      </p>
    </div>
  );
}

/** The last seven days as an array, as in the execution panels. */
export function Week({ attempts, streak }: Progress) {
  const practised = new Set(attempts.map(({ day }) => day));
  const today = dayOf(new Date());
  const days = [6, 5, 4, 3, 2, 1, 0].map((back) => dayBefore(today, back));
  return (
    <div>
      <p className="flex items-baseline justify-between gap-4">
        <span className="text-xl font-semibold">
          {streak === 0 ? "No streak yet" : streak === 1 ? "1 day streak" : `${streak} days in a row`}
        </span>
      </p>
      <ol className="mt-2 flex gap-1.5" aria-label="Practice in the last seven days">
        {days.map((day) => {
          const done = practised.has(day);
          const letter = new Date(`${day}T00:00:00Z`).toLocaleDateString("en", { weekday: "narrow", timeZone: "UTC" });
          return (
            <li key={day} className="flex-1 text-center">
              <span
                className={`grid h-10 place-items-center rounded-md border-2 ${done ? "border-expected bg-expected/20" : "border-line"}`}
              >
                {done && <Check size={16} className="text-expected" aria-hidden />}
                <span className="sr-only">{done ? "practised" : "no practice"}</span>
              </span>
              <span className={`text-[12px] ${day === today ? "text-ink" : "text-soft"}`}>{letter}</span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}

/** Each kind of mistake, with how much of it was in the thinking and in the code. */
export function AreaBars({ areas, tips }: { areas: Progress["areas"]; tips?: boolean }) {
  const most = Math.max(1, ...areas.map(({ count }) => count));
  return (
    <ul className="space-y-3.5">
      {areas.map(({ area, count, inThinking, inCode }) => (
        <li key={area}>
          <p className="flex justify-between gap-4">
            {AREAS[area].name}
            <span className="tabular-nums">
              {count} <span className="text-soft">{count === 1 ? "time" : "times"}</span>
            </span>
          </p>
          <div aria-hidden className="mt-1 flex h-2 gap-0.5" style={{ width: `${(count / most) * 100}%` }}>
            {inThinking > 0 && <span className="rounded-full bg-thinking" style={{ flexGrow: inThinking }} />}
            {inCode > 0 && <span className="rounded-full bg-code" style={{ flexGrow: inCode }} />}
          </div>
          <p className="mt-1 text-[13px] text-soft">
            {[inThinking && `${inThinking} in your thinking`, inCode && `${inCode} in your code`].filter(Boolean).join(", ")}
            {tips && `. ${AREAS[area].tip}`}
          </p>
        </li>
      ))}
    </ul>
  );
}

export function AttemptRow({ attempt, problems }: { attempt: Attempt; problems: Problem[] }) {
  const { problem, day, solved, mistakes } = attempt;
  return (
    <li className="flex items-start gap-3 py-3">
      <span
        className={`mt-0.5 grid size-6 shrink-0 place-items-center rounded-full ${solved ? "bg-expected/20 text-expected" : "bg-error/15 text-error"}`}
      >
        {solved ? <Check size={14} aria-hidden /> : <X size={14} aria-hidden />}
        <span className="sr-only">{solved ? "Solved" : "Had a mistake"}</span>
      </span>
      <div className="min-w-0 flex-1">
        <p className="flex justify-between gap-4">
          <a href={`#/solve/${problem}`} className="font-medium underline-offset-4 hover:underline">
            {titleOf(problems, problem)}
          </a>
          <span className="shrink-0 text-[13px] text-soft">{dayName(day)}</span>
        </p>
        <p className="text-soft">
          {solved ? "Logic and code both passed." : mistakes.map(({ cause }) => cause).join(" ")}
        </p>
      </div>
    </li>
  );
}

/** What a report earned, shown once, in the report itself. */
export function Earned({ gain }: { gain: Gain }) {
  const total = gain.awards.reduce((sum, { xp }) => sum + xp, 0);
  if (!total && !gain.achievements.length) return null;
  const names = gain.awards.map(({ rule }) => RULES.find(({ id }) => id === rule)!.done);
  return (
    <p role="status" className="flex flex-wrap items-center gap-x-2.5 gap-y-1">
      <Sparkles size={17} className="text-thinking" aria-hidden />
      {total > 0 && <strong className="font-semibold tabular-nums">+{total} XP</strong>}
      {names.length > 0 && <span className="text-soft">{names.join(", ")}</span>}
      {gain.achievements.map(({ id, name }) => (
        <a key={id} href="#/achievements" className="rounded border border-thinking/60 px-2 py-0.5 text-thinking">
          {name}
        </a>
      ))}
    </p>
  );
}
