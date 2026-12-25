import { Check } from "lucide-react";

export interface Stage {
  name: string;
  done: boolean;
}

/** Where the student is. The first stage that is not done is the current one. */
export function Progress({ stages }: { stages: Stage[] }) {
  const current = stages.findIndex((stage) => !stage.done);
  return (
    <ol aria-label="Progress" className="flex items-center gap-1.5 sm:gap-2.5">
      {stages.map(({ name, done }, index) => (
        <li
          key={name}
          aria-current={index === current ? "step" : undefined}
          className="flex items-center gap-1.5 sm:gap-2.5"
        >
          {index > 0 && (
            <span
              aria-hidden
              className={`h-0.5 w-3 rounded-full transition-colors duration-300 max-[359px]:hidden sm:w-6 ${stages[index - 1]!.done ? "bg-thinking" : "bg-line"}`}
            />
          )}
          <span
            className={`flex items-center gap-1.5 text-[13px] transition-colors duration-300 sm:text-[14px] ${
              index === current ? "font-semibold text-ink" : done ? "text-ink" : "text-soft"
            }`}
          >
            <span
              aria-hidden
              className={`grid size-4 place-items-center rounded-full border-2 transition-colors duration-300 ${
                done
                  ? "border-thinking bg-thinking text-ground"
                  : index === current
                    ? "border-thinking"
                    : "border-edge"
              }`}
            >
              {done && <Check size={10} strokeWidth={4} />}
            </span>
            {name}
            {done && <span className="sr-only">done</span>}
          </span>
        </li>
      ))}
    </ol>
  );
}
