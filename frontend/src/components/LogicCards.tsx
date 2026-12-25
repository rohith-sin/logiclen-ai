import { motion } from "framer-motion";
import type { Logic, LogicStepSpec, StepName } from "../types";

interface Props {
  steps: LogicStepSpec[];
  logic: Logic;
  confirmed: boolean;
  disabled: boolean;
  answers: Partial<Record<StepName, string>>;
  onAnswer: (step: StepName, answer: string) => void;
}

/** The student's logic as a thread. A step they have not said is an open stop on it. */
export function LogicCards({ steps, logic, confirmed, disabled, answers, onAnswer }: Props) {
  // An optional step is shown only if the student said it.
  const shown = steps.filter(({ name, optional }) => !optional || logic[name]?.expression);
  return (
    <ol className="relative">
      {shown.map(({ name, label }, index) => {
        const step = logic[name];
        const question = logic.ambiguities.find((item) => item.step === name);
        const open = Boolean(question);
        return (
          <li key={name} className="relative pb-2 pl-8 last:pb-0">
            {index < shown.length - 1 && (
              <motion.span
                aria-hidden
                className="absolute top-[22px] left-[7px] h-full w-0.5 origin-top bg-thinking"
                initial={{ scaleY: 0 }}
                animate={{ scaleY: 1 }}
                transition={{ duration: 0.12, delay: index * 0.1, ease: "linear" }}
              />
            )}
            <span
              aria-hidden
              className={`absolute top-3.5 left-0 size-4 rounded-full border-2 transition-colors duration-300 ${
                open
                  ? "border-warning bg-ground"
                  : confirmed
                    ? "border-thinking bg-thinking"
                    : "border-thinking bg-ground"
              }`}
            />
            <div
              className={`rounded-md px-3 py-2 ${open ? "bg-ground ring-1 ring-warning/50" : "bg-raised"}`}
            >
              <div className="flex flex-wrap items-baseline justify-between gap-x-4">
                <span className="text-soft">{label}</span>
                {step?.expression && <code className="font-mono text-[14px] break-words">{step.expression}</code>}
              </div>
              {step?.evidence && (
                <p className="text-[13px] text-soft">
                  {step.status === "stated" ? "You said" : "Worked out from"} “{step.evidence}”
                </p>
              )}
              {question && (
                <div className="mt-1 space-y-2">
                  <label className="block">
                    <span className="mb-1 block">{question.question}</span>
                    <input
                      className="field"
                      value={answers[name] ?? ""}
                      disabled={disabled}
                      maxLength={300}
                      placeholder="Answer in a full sentence, in your own words"
                      onChange={(event) => onAnswer(name, event.target.value)}
                    />
                  </label>
                  {question.readings.length > 0 && (
                    <div className="flex flex-wrap items-center gap-2 text-soft">
                      Did you mean
                      {question.readings.map((reading) => (
                        <button
                          key={reading}
                          className="btn px-2 py-1 font-mono text-[13px]"
                          disabled={disabled}
                          onClick={() => onAnswer(name, reading)}
                        >
                          {reading}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
