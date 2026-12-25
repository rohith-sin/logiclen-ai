import { ArrowRight, Play, RotateCcw } from "lucide-react";
import { AreaBars, AttemptRow, LevelBar, Week } from "../components/ProgressParts";
import { advise, type Progress } from "../progress";
import type { Problem } from "../types";

export function Dashboard({ progress, problems }: { progress: Progress; problems: Problem[] }) {
  const { attempts, solved, explained, correct, areas } = progress;
  const advice = advise(progress, problems);
  const facts = [
    { name: "Problems solved", value: `${solved.size} of ${problems.length}` },
    { name: "Logic explained correctly", value: `${explained.size} of ${problems.length}` },
    {
      name: "Attempts without a mistake",
      value: `${correct} of ${attempts.length}`,
      more: `${Math.round((correct / attempts.length) * 100)}%`,
    },
  ];
  return (
    <div className="page space-y-9">
      <div className="grid gap-x-12 gap-y-8 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <section aria-labelledby="next-title" className="flex flex-col justify-between gap-6">
          <div>
            <h1 className="text-3xl font-semibold tracking-tight">Welcome back</h1>
            {advice && (
              <>
                <h2 id="next-title" className="mt-6 text-soft">
                  {advice.retry ? "Pick up where you left off" : "Recommended next"}
                </h2>
                <p className="mt-1 text-[1.7rem] leading-tight font-semibold tracking-tight">{advice.problem.title}</p>
                <p className="mt-2 max-w-[60ch] text-[16px]">{advice.reason}</p>
              </>
            )}
          </div>
          <div className="flex flex-wrap gap-3">
            {advice && (
              <a href={`#/solve/${advice.problem.id}`} className="btn btn-main btn-large">
                {advice.retry ? <RotateCcw size={17} aria-hidden /> : <Play size={17} fill="currentColor" aria-hidden />}
                {advice.retry ? "Try it again" : "Start"}
              </a>
            )}
            <a href="#/problems" className="btn btn-large">
              All problems
            </a>
          </div>
        </section>
        <div className="space-y-7 rounded-lg border border-line bg-panel p-5">
          <LevelBar {...progress} />
          <Week {...progress} />
        </div>
      </div>

      <dl className="grid gap-x-10 gap-y-4 border-y border-line py-5 sm:grid-cols-3">
        {facts.map(({ name, value, more }) => (
          <div key={name}>
            <dt className="text-soft">{name}</dt>
            <dd className="mt-0.5 text-xl font-semibold tabular-nums">
              {value} {more && <span className="text-[15px] font-normal text-soft">({more})</span>}
            </dd>
          </div>
        ))}
      </dl>

      <div className="grid gap-x-12 gap-y-9 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <section aria-labelledby="recent-title">
          <h2 id="recent-title" className="text-xl font-semibold">
            Recent activity
          </h2>
          <ul className="mt-2 divide-y divide-line">
            {attempts
              .slice(-5)
              .reverse()
              .map((attempt) => (
                <AttemptRow key={attempt.id} attempt={attempt} problems={problems} />
              ))}
          </ul>
        </section>
        <section aria-labelledby="common-title">
          <h2 id="common-title" className="mb-4 text-xl font-semibold">
            Common mistakes
          </h2>
          {areas.length ? (
            <>
              <AreaBars areas={areas.slice(0, 3)} />
              <a href="#/mistakes" className="btn mt-5">
                Open mistake memory <ArrowRight size={16} aria-hidden />
              </a>
            </>
          ) : (
            <p className="text-soft">No mistakes so far. When LogicLens finds one, it is counted here.</p>
          )}
        </section>
      </div>
    </div>
  );
}
