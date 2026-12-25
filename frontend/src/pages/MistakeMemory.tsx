import { RotateCcw, Trash2 } from "lucide-react";
import { useState } from "react";
import { AreaBars, dayName, titleOf } from "../components/ProgressParts";
import { advise, AREAS, clearProgress, type Attempt, type Progress } from "../progress";
import type { Problem } from "../types";

const SHOWN = 8;

export function MistakeMemory({ progress, problems }: { progress: Progress; problems: Problem[] }) {
  const { attempts, areas, repeated, open } = progress;
  const [all, setAll] = useState(false);
  const mistakes = attempts.flatMap((attempt) => attempt.mistakes.map((mistake) => ({ attempt, mistake }))).reverse();
  const advice = advise(progress, problems);

  return (
    <div className="page space-y-9">
      <header>
        <h1 className="text-3xl font-semibold tracking-tight">Mistake memory</h1>
        <p className="mt-2 max-w-[64ch] text-soft">
          Every mistake LogicLens found in your own work, so you can see which ones keep coming back. It is
          kept in this browser only, without your code, your words or your voice.
        </p>
      </header>

      {mistakes.length === 0 ? (
        <section className="rounded-lg border border-dashed border-line p-6">
          <h2 className="text-xl font-semibold">Nothing to remember yet</h2>
          <p className="mt-1.5 max-w-[60ch] text-soft">
            {attempts.length
              ? "None of your attempts had a mistake."
              : "Explain and solve a problem. If your thinking and your code part, the mistake is kept here. Examples are not counted."}
          </p>
          {advice && (
            <a href={`#/solve/${advice.problem.id}`} className="btn btn-main mt-5">
              Start {advice.problem.title}
            </a>
          )}
        </section>
      ) : (
        <>
          {open.length > 0 && (
            <section aria-labelledby="open-title">
              <h2 id="open-title" className="text-xl font-semibold">
                Not solved yet
              </h2>
              <ul className="mt-3 grid gap-3 lg:grid-cols-2">
                {open.map((attempt) => (
                  <li
                    key={attempt.id}
                    className="flex flex-wrap items-center justify-between gap-4 rounded-lg border border-line bg-panel p-4"
                  >
                    <div className="min-w-0 flex-1 basis-56">
                      <p className="font-medium">{titleOf(problems, attempt.problem)}</p>
                      <p className="text-soft">{attempt.mistakes[0]?.cause}</p>
                    </div>
                    <a
                      href={`#/solve/${attempt.problem}`}
                      className="btn"
                      aria-label={`Retry ${titleOf(problems, attempt.problem)}`}
                    >
                      <RotateCcw size={16} aria-hidden /> Retry
                    </a>
                  </li>
                ))}
              </ul>
            </section>
          )}

          <div className="grid gap-x-12 gap-y-9 lg:grid-cols-2">
            <section aria-labelledby="often-title">
              <h2 id="often-title" className="mb-4 text-xl font-semibold">
                What goes wrong most
              </h2>
              <AreaBars areas={areas} tips />
              {repeated.length > 0 && (
                <div className="mt-6 border-l-4 border-thinking pl-4">
                  <h3 className="font-semibold">Ideas that came up again</h3>
                  <ul className="mt-1">
                    {repeated.map(({ title, count }) => (
                      <li key={title}>
                        {title} <span className="text-soft tabular-nums">{count} times</span>
                      </li>
                    ))}
                  </ul>
                  <p className="mt-1 text-[13px] text-soft">Suggested by Sarvam Prism when it was sure.</p>
                </div>
              )}
            </section>
            <History attempts={attempts} problems={problems} advice={advice} />
          </div>

          <section aria-labelledby="list-title">
            <h2 id="list-title" className="text-xl font-semibold">
              Recent mistakes
            </h2>
            <ul className="mt-2 divide-y divide-line">
              {mistakes.slice(0, all ? undefined : SHOWN).map(({ attempt, mistake }, index) => (
                <li key={`${attempt.id}-${index}`} className="grid gap-x-6 gap-y-1 py-3 sm:grid-cols-[minmax(0,1fr)_auto]">
                  <div>
                    <p>{mistake.cause}</p>
                    <p className="text-[13px] text-soft">
                      <span className={mistake.kind === "conceptual" ? "text-thinking" : "text-code"}>
                        {mistake.kind === "conceptual" ? "In your thinking" : "In your code"}
                      </span>
                      , {AREAS[mistake.area].name.toLowerCase()}
                      {mistake.idea && `. Possible reason: ${mistake.idea.toLowerCase()}`}
                    </p>
                  </div>
                  <p className="text-[13px] text-soft sm:text-right">
                    {titleOf(problems, attempt.problem)}, {dayName(attempt.day, true)}
                  </p>
                </li>
              ))}
            </ul>
            {mistakes.length > SHOWN && !all && (
              <button className="btn mt-3" onClick={() => setAll(true)}>
                Show all {mistakes.length}
              </button>
            )}
          </section>
        </>
      )}
      {attempts.length > 0 && <Clear />}
    </div>
  );
}

function History({
  attempts,
  problems,
  advice,
}: {
  attempts: Attempt[];
  problems: Problem[];
  advice: ReturnType<typeof advise>;
}) {
  const recent = attempts.slice(-16);
  const half = Math.floor(attempts.length / 2);
  const share = (part: Attempt[]) => Math.round((part.filter(({ solved }) => solved).length / part.length) * 100);
  return (
    <section aria-labelledby="history-title">
      <h2 id="history-title" className="text-xl font-semibold">
        Your improvement
      </h2>
      <p className="mt-1 text-soft">
        {attempts.length < 4
          ? "After four attempts, LogicLens compares your earlier and later ones here."
          : `Attempts without a mistake: ${share(attempts.slice(0, half))}% of your earlier ones, ${share(attempts.slice(half))}% of your later ones.`}
      </p>
      {recent.length > 1 && (
        <>
          <ol aria-label="Share of inputs that your code passed, oldest attempt first" className="mt-4 flex h-32 items-end gap-1.5 border-b border-line">
            {recent.map((attempt) => {
              const share = attempt.tested ? attempt.passed / attempt.tested : 0;
              const text = `${titleOf(problems, attempt.problem)}: your code passed ${attempt.passed} of ${attempt.tested} inputs`;
              return (
                <li
                  key={attempt.id}
                  title={text}
                  className={`max-w-10 min-w-2 flex-1 rounded-t ${attempt.solved ? "bg-expected" : "bg-error"}`}
                  style={{ height: `${Math.max(share * 100, 4)}%` }}
                >
                  <span className="sr-only">{text}</span>
                </li>
              );
            })}
          </ol>
          <p className="mt-2 text-[13px] text-soft">
            Each column is one attempt. Its height is the share of inputs your code passed. <span className="text-expected">Green</span> had no mistake,{" "}
            <span className="text-error">coral</span> had one.
          </p>
        </>
      )}
      {advice && (
        <div className="mt-6">
          <h3 className="font-semibold">Recommended practice</h3>
          <p className="mt-0.5">
            <a href={`#/solve/${advice.problem.id}`} className="underline underline-offset-4">
              {advice.problem.title}
            </a>
          </p>
          <p className="text-soft">{advice.reason}</p>
        </div>
      )}
    </section>
  );
}

/** Asks once more, because it cannot be undone. */
export function Clear() {
  const [asking, setAsking] = useState(false);
  return (
    <section className="flex flex-wrap items-center gap-3 border-t border-line pt-5">
      {asking ? (
        <>
          <p className="mr-2">This removes every attempt, your XP and your achievements. It cannot be undone.</p>
          <button className="btn border-error text-error" onClick={() => (clearProgress(), setAsking(false))}>
            Clear everything
          </button>
          <button className="btn" autoFocus onClick={() => setAsking(false)}>
            Keep it
          </button>
        </>
      ) : (
        <button className="btn btn-quiet" onClick={() => setAsking(true)}>
          <Trash2 size={16} aria-hidden /> Clear my history
        </button>
      )}
    </section>
  );
}
