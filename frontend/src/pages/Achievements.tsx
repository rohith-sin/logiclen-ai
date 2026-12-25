import { Brain, Bug, CalendarCheck, Fence, Flag, Undo2, type LucideIcon } from "lucide-react";
import { dayName, LevelBar } from "../components/ProgressParts";
import { RULES, type Progress } from "../progress";

const ICONS: Record<string, LucideIcon> = {
  first: Flag,
  hunter: Bug,
  boundary: Fence,
  logic: Brain,
  comeback: Undo2,
  learner: CalendarCheck,
};

export function Achievements({ progress }: { progress: Progress }) {
  const { achievements, awards } = progress;
  return (
    <div className="page space-y-10">
      <header className="grid items-end gap-x-12 gap-y-6 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">Achievements</h1>
          <p className="mt-2 max-w-[60ch] text-soft">
            {achievements.filter(({ day }) => day).length} of {achievements.length} reached. Each one needs your own
            work. Examples do not count.
          </p>
        </div>
        <LevelBar {...progress} />
      </header>

      <ul className="grid gap-4 lg:grid-cols-2 xl:grid-cols-3">
        {achievements.map(({ id, name, goal, have, need, day }) => {
          const Icon = ICONS[id]!;
          return (
            <li
              key={id}
              className={`flex gap-4 rounded-lg border p-5 ${day ? "border-thinking/60 bg-thinking/10" : "border-line bg-panel"}`}
            >
              <span
                className={`grid size-11 shrink-0 place-items-center rounded-md ${day ? "bg-thinking text-ground" : "bg-raised text-soft"}`}
              >
                <Icon size={21} aria-hidden />
              </span>
              <div>
                <h2 className="text-[17px] font-semibold">{name}</h2>
                <p className="text-soft">{goal}</p>
                <p className={`mt-2 text-[13px] tabular-nums ${day ? "text-thinking" : "text-soft"}`}>
                  {day ? `Reached ${dayName(day, true)}` : need > 1 ? `${have} of ${need}` : "Not reached yet"}
                </p>
              </div>
            </li>
          );
        })}
      </ul>

      <section aria-labelledby="xp-title">
        <h2 id="xp-title" className="text-xl font-semibold">
          How you earn XP
        </h2>
        <table className="mt-3 w-full max-w-[52rem] text-left">
          <thead className="text-[13px] text-soft">
            <tr>
              <th className="py-2 font-normal">For</th>
              <th className="py-2 text-right font-normal">XP</th>
              <th className="py-2 pl-6 text-right font-normal">Times earned</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line border-y border-line">
            {RULES.map(({ id, xp, name, detail }) => (
              <tr key={id} className="align-top">
                <td className="py-3 pr-4">
                  {name}
                  <span className="block text-[13px] text-soft">{detail}</span>
                </td>
                <td className="py-3 text-right tabular-nums">{xp}</td>
                <td className="py-3 pl-6 text-right whitespace-nowrap tabular-nums">
                  {awards.filter(({ rule }) => rule === id).length}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
