import { Check, Lightbulb, LoaderCircle, Pencil } from "lucide-react";
import { useState } from "react";
import type { Logic, LogicStepSpec, StepName } from "../types";
import { findDoubt, settle } from "../spokenCode";
import { LogicCards } from "./LogicCards";
import { VoiceInput } from "./VoiceInput";

export type ThinkingTask = "transcribing" | "reading" | null;

interface Props {
  steps: LogicStepSpec[];
  explanation: string;
  /** What speech recognition returned, before any edits. */
  heard: { text: string; note: string } | null;
  logic: Logic | null;
  confirmed: boolean;
  task: ThinkingTask;
  locked: boolean;
  error: string | null;
  onExplanation: (text: string) => void;
  onAudio: (audio: Blob, language: string) => void;
  onError: (message: string) => void;
  onRead: (text: string) => void;
  onConfirm: () => void;
  onEdit: () => void;
}

export function ThinkingPanel(props: Props) {
  const { explanation, heard, logic, confirmed, task, locked, error } = props;
  const [answers, setAnswers] = useState<Partial<Record<StepName, string>>>({});
  const [kept, setKept] = useState<string[]>([]);
  const doubt = heard ? findDoubt(explanation, kept) : null;
  const busy = locked || task !== null;
  const open = logic?.ambiguities.length ?? 0;
  const given = logic?.ambiguities.map((q) => answers[q.step]?.trim()).filter(Boolean) ?? [];

  const sendAnswers = () => {
    // Only the student's words are added. Our question must never be read as theirs.
    const text = [explanation.trim(), ...given].join("\n");
    setAnswers({});
    props.onRead(text);
  };

  return (
    <section aria-labelledby="thinking-title" className="flex flex-col overflow-hidden bg-panel lg:min-h-0 lg:rounded-lg lg:border lg:border-line">
      <header className="flex h-12 shrink-0 items-center justify-between border-b-2 border-thinking px-4">
        <h2 id="thinking-title" className="flex items-center gap-2 text-[16px] font-semibold">
          <Lightbulb size={17} className="text-thinking" aria-hidden />
          Your thinking
        </h2>
        {confirmed && (
          <span className="flex items-center gap-1.5 text-thinking">
            <Check size={16} aria-hidden /> Confirmed
          </span>
        )}
      </header>

      <div className="flex-1 space-y-4 p-4 lg:min-h-0 lg:overflow-y-auto">
        {!logic ? (
          <>
            <VoiceInput disabled={busy} onAudio={props.onAudio} onError={props.onError} />
            <label className="block">
              <span className="mb-1.5 block">
                {heard
                  ? "Fix any words that were heard wrongly. Keep your own logic."
                  : "Explain how you would solve it, in any mix of languages."}
              </span>
              <textarea
                className="field min-h-44 resize-y text-[16px] leading-relaxed lg:min-h-60"
                value={explanation}
                maxLength={2000}
                readOnly={busy}
                placeholder="What do you do first? What do you repeat? What do you print?"
                onChange={(event) => props.onExplanation(event.target.value)}
              />
            </label>
            {doubt && (
              <div role="group" aria-label="Check one expression" className="flex flex-wrap items-center gap-2 border-l-4 border-warning pl-3">
                <p>What did you say here?</p>
                <button className="btn" disabled={busy} onClick={() => setKept([...kept, doubt.id])}>
                  {doubt.heard}
                </button>
                <button
                  className="btn"
                  disabled={busy}
                  onClick={() => props.onExplanation(settle(explanation, doubt))}
                >
                  {doubt.other}
                </button>
              </div>
            )}
            {heard && (
              <p className="text-[13px] text-soft">
                {heard.note} Heard: “{heard.text}”
              </p>
            )}
          </>
        ) : (
          <>
            <div className="flex items-start justify-between gap-3">
              <blockquote className="whitespace-pre-line lg:max-h-[7.1rem] lg:overflow-y-auto text-soft">
                {explanation}
              </blockquote>
              <button className="btn btn-quiet -mt-1" disabled={busy} onClick={props.onEdit}>
                <Pencil size={14} aria-hidden /> Change
              </button>
            </div>
            <LogicCards
              steps={props.steps}
              logic={logic}
              confirmed={confirmed}
              disabled={busy}
              answers={answers}
              onAnswer={(step, answer) => setAnswers((all) => ({ ...all, [step]: answer }))}
            />
          </>
        )}
      </div>

      <footer className="flex min-h-16 shrink-0 flex-wrap items-center justify-between gap-3 border-t border-line px-4 py-3">
        <p role="status" className={`min-w-0 flex-1 basis-52 ${error ? "text-error" : "text-soft"}`}>
          {error ??
            (task === "transcribing"
              ? "Writing down what you said…"
              : task === "reading"
                ? "Reading your logic…"
                : open
                  ? `${open === 1 ? "One step is" : `${open} steps are`} not clear yet.`
                  : logic && !confirmed
                    ? "Is this what you meant? Mistakes are not corrected."
                    : confirmed
                      ? "You confirmed this logic."
                      : "")}
        </p>
        {!logic ? (
          <button
            className="btn btn-main"
            disabled={busy || explanation.trim().length < 3}
            onClick={() => props.onRead(explanation.trim())}
          >
            {task && <LoaderCircle size={16} className="animate-spin" aria-hidden />}
            Read my logic
          </button>
        ) : open ? (
          <button className="btn btn-main" disabled={busy || !given.length} onClick={sendAnswers}>
            {task && <LoaderCircle size={16} className="animate-spin" aria-hidden />}
            Add my answers
          </button>
        ) : (
          !confirmed && (
            <button className="btn btn-main" disabled={busy} onClick={props.onConfirm}>
              <Check size={16} aria-hidden /> Yes, this is my logic
            </button>
          )
        )}
      </footer>
    </section>
  );
}
