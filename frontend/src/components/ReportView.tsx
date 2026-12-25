import { ArrowLeft, Check, CircleCheck, Code2, Lightbulb, Wrench, X } from "lucide-react";
import { useEffect, useRef, type ReactNode } from "react";
import { STEPS, VERSIONS } from "../content";
import { findSpan } from "../highlight";
import type { Finding, Logic, Report, StepName, Tally, Verdict, Version } from "../types";
import type { Focus } from "./CodeEditor";
import { Threads } from "./Threads";

const ORDER: Version[] = ["expected", "intended", "code"];
const DIAGNOSIS: Partial<Record<Verdict, string>> = {
  correct: "No mistake found",
  conceptual: "The mistake is in your thinking",
  implementation: "The mistake is in your code",
  both: "Two separate mistakes",
  explanation_differs: "Your explanation and your code differ",
};

interface Props {
  report: Report;
  logic: Logic;
  code: string;
  onBack: () => void;
  onFixLogic: () => void;
  onFixCode: (focus: Focus | null) => void;
}

const printed = (output: string) => output.trim() || "nothing";
const list = (values: number[]) => `[${values.join(", ")}]`;
const focusOf = ({ explanation: { line, expression } }: Finding): Focus | null =>
  line ? { line, expression } : null;

export function ReportView({ report, logic, code, onBack, onFixLogic, onFixCode }: Props) {
  const title = useRef<HTMLHeadingElement>(null);
  useEffect(() => title.current?.focus({ preventScroll: true }), []);
  const { findings, runs, verdict } = report;
  const first = findings[0];
  const inThinking = first?.kind === "conceptual";
  const sameInput = findings.length === 2 && list(first!.input.a) === list(findings[1]!.input.a);

  return (
    <main className="min-h-0 flex-1 overflow-y-auto">
      <header className="border-b border-line bg-panel">
        <div className="mx-auto grid max-w-[90rem] items-end gap-x-12 gap-y-6 px-5 py-7 sm:px-8 lg:grid-cols-[minmax(0,1fr)_24rem]">
          <div>
            <p
              className={`flex items-center gap-2 text-[17px] font-semibold ${first ? "text-error" : "text-expected"}`}
            >
              {first ? <X size={20} aria-hidden /> : <CircleCheck size={20} aria-hidden />}
              {DIAGNOSIS[verdict]}
            </p>
            <h1
              ref={title}
              tabIndex={-1}
              className="mt-2 max-w-[38ch] text-[1.7rem] leading-snug font-semibold tracking-tight text-pretty outline-none sm:text-[2rem]"
            >
              {report.summary}
            </h1>
            <div className="mt-5 flex flex-wrap gap-3">
              {first && (
                <button
                  className="btn btn-main"
                  onClick={() => (inThinking ? onFixLogic() : onFixCode(focusOf(first)))}
                >
                  <Wrench size={16} aria-hidden /> {inThinking ? "Fix my logic" : "Fix my code"} and
                  retry
                </button>
              )}
              <button className="btn" onClick={onBack}>
                <ArrowLeft size={16} aria-hidden /> Back to code
              </button>
            </div>
          </div>
          <div className="space-y-4">
            <TallyBar name="Your intended logic" tally={report.intended_tally} tone="bg-thinking" />
            <TallyBar name="Your code" tally={report.code_tally} tone="bg-code" />
            {report.assumptions.length > 0 && (
              <p className="text-[13px] text-soft">
                Assumed, because you did not say it: {report.assumptions.join(" ")}
              </p>
            )}
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-[90rem] space-y-6 px-5 py-6 sm:px-8">
        {findings.length === 2 && (
          <p className="border-l-4 border-warning pl-4">
            These two mistakes are separate.{" "}
            {sameInput
              ? "Both can be seen on the same input."
              : "Each one is shown on its own input, so the numbers below are from different runs."}
          </p>
        )}
        {findings.map((finding, index) => (
          <FindingView
            key={finding.kind}
            finding={finding}
            place={findings.length === 2 ? `Mistake ${index + 1} of 2,` : ""}
            logic={logic}
            code={code}
            onFixCode={onFixCode}
          />
        ))}
        {!first && runs && (
          <section className="rounded-lg border border-line bg-panel p-5 sm:p-6">
            <h2 className="text-xl font-semibold">All three gave the same result</h2>
            <p className="mt-1 mb-5 text-soft">
              Shown on <code className="font-mono text-ink">{list(runs.input.a)}</code>. Passing every
              test is strong evidence, not a proof.
            </p>
            <Outputs
              outputs={{
                expected: runs.expected.result.output,
                intended: runs.intended.result.output,
                code: runs.code.result.output,
              }}
            />
            <div className="mt-6">
              <Threads
                values={runs.input.a}
                baseline={{ version: "intended", label: "Your thinking" }}
                other={{ version: "code", label: "Your code" }}
                parts={null}
                description="Your thinking and your code stay together along the whole array."
              />
            </div>
          </section>
        )}
        {runs && <Playback runs={runs} />}
      </div>
    </main>
  );
}

function TallyBar({ name, tally, tone }: { name: string; tally: Tally | null; tone: string }) {
  if (!tally) return null;
  return (
    <div>
      <p className="mb-1.5 flex justify-between gap-4">
        <span>{name}</span>
        <span className="tabular-nums">
          {tally.passed} of {tally.tested} <span className="text-soft">inputs passed</span>
        </span>
      </p>
      <div className="flex h-2 gap-0.5 overflow-hidden rounded-full" aria-hidden>
        <span className={tone} style={{ flexGrow: tally.passed }} />
        <span className="bg-error" style={{ flexGrow: tally.tested - tally.passed }} />
      </div>
    </div>
  );
}

function FindingView({
  finding,
  place,
  logic,
  code,
  onFixCode,
}: {
  finding: Finding;
  place: string;
  logic: Logic;
  code: string;
  onFixCode: Props["onFixCode"];
}) {
  const { divergence: split, explanation } = finding;
  const thinking = finding.kind === "conceptual";
  const Icon = thinking ? Lightbulb : Code2;
  const outputs = {
    expected: finding.expected_output,
    intended: finding.intended_output,
    code: finding.code_output,
  };
  const label = (version: Version) => ({ version, label: VERSIONS[version].name });

  return (
    <section className="grid gap-x-10 gap-y-7 rounded-lg border border-line bg-panel p-5 sm:p-6 xl:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
      <div>
        <p
          className={`flex items-center gap-2 font-semibold ${thinking ? "text-thinking" : "text-code"}`}
        >
          <Icon size={18} aria-hidden />
          {place ? `${place} in` : "In"} your {thinking ? "thinking" : "code"}
        </p>
        <h2 className="mt-1.5 text-2xl leading-snug font-semibold tracking-tight text-balance">
          {explanation.cause}
        </h2>
        <p className="mt-2 max-w-[62ch] text-[16px]">{explanation.example}</p>
        <div className="my-5">
          {thinking ? (
            <StepEvidence steps={finding.steps_to_review} logic={logic} />
          ) : (
            <CodeEvidence code={code} focus={focusOf(finding)} onFixCode={onFixCode} />
          )}
        </div>
        <p className="max-w-[62ch] text-soft">{explanation.scope}</p>
      </div>

      <div className="min-w-0">
        <p className="mb-3 flex flex-wrap items-baseline justify-between gap-x-4">
          <span>
            <span className="text-soft">What each one prints for </span>
            <code className="font-mono text-[16px]">{list(finding.input.a)}</code>
          </span>
          <span className="text-[13px] text-soft">The simplest input found that shows this</span>
        </p>
        <Outputs outputs={outputs} />
        <div className="mt-6">
          <Threads
            values={finding.input.a}
            baseline={label(split.baseline)}
            other={label(split.other)}
            parts={split.element ?? "end"}
            description={`${explanation.example} ${VERSIONS[split.baseline].name} prints ${printed(outputs[split.baseline])}. ${VERSIONS[split.other].name} prints ${printed(outputs[split.other])}.`}
          />
        </div>
      </div>
    </section>
  );
}

function Outputs({ outputs }: { outputs: Record<Version, string> }) {
  return (
    <dl className="grid grid-cols-3 gap-2 sm:gap-3">
      {ORDER.map((version) => {
        const value = printed(outputs[version]);
        const same = value === printed(outputs.expected);
        const { name, text, rule } = VERSIONS[version];
        return (
          <div key={version} className={`rounded-md border-t-4 bg-raised px-3 py-3 sm:px-4 ${rule}`}>
            <dt className={`font-medium ${text}`}>{name}</dt>
            <dd>
              <span
                className={`my-1 block truncate font-mono leading-tight ${value.length > 5 ? "text-lg" : "text-3xl"}`}
                title={value}
              >
                {value}
              </span>
              <span className={`flex items-center gap-1.5 text-[13px] ${same ? "text-soft" : "text-error"}`}>
                {version === "expected" ? (
                  "The checked answer"
                ) : same ? (
                  <>
                    <Check size={14} aria-hidden /> Matches
                  </>
                ) : (
                  <>
                    <X size={14} aria-hidden /> Different
                  </>
                )}
              </span>
            </dd>
          </div>
        );
      })}
    </dl>
  );
}

function StepEvidence({ steps, logic }: { steps: StepName[]; logic: Logic }) {
  if (!steps.length) return null;
  return (
    <div className="space-y-2">
      <p className="text-soft">Think again about {steps.length === 1 ? "this step" : "these steps"}:</p>
      {STEPS.filter(({ name }) => steps.includes(name)).map(({ name, label }) => (
        <div key={name} className="rounded-md border border-error/60 bg-error/10 px-4 py-3">
          <p className="flex flex-wrap items-baseline justify-between gap-x-4">
            {label}
            <code className="font-mono text-[16px]">
              <mark className="mistake-text bg-transparent text-ink">{logic[name].expression}</mark>
            </code>
          </p>
          {logic[name].evidence && (
            <p className="text-[13px] text-soft">
              {logic[name].status === "stated" ? "You said" : "Worked out from"} “{logic[name].evidence}”
            </p>
          )}
        </div>
      ))}
    </div>
  );
}

function CodeEvidence({
  code,
  focus,
  onFixCode,
}: {
  code: string;
  focus: Focus | null;
  onFixCode: Props["onFixCode"];
}) {
  if (!focus) return null;
  const lines = code.split("\n");
  const from = Math.max(0, focus.line - 3);
  const show = (text: string): ReactNode => {
    const span = findSpan(text, focus.expression);
    if (!span) return text;
    return (
      <>
        {text.slice(0, span[0])}
        <mark className="mistake-text bg-transparent text-ink">{text.slice(...span)}</mark>
        {text.slice(span[1])}
      </>
    );
  };
  return (
    <figure>
      <div className="overflow-x-auto rounded-md border border-line bg-ground py-2.5 font-mono text-[14px] leading-6">
        {lines.slice(from, focus.line + 2).map((text, offset) => {
          const number = from + offset + 1;
          const here = number === focus.line;
          return (
            <div key={number} className={`flex min-w-max pr-4 ${here ? "mistake-line" : "text-soft"}`}>
              <span className="w-12 shrink-0 pr-4 text-right text-soft select-none">{number}</span>
              <code className="whitespace-pre">{here ? show(text) : text || " "}</code>
            </div>
          );
        })}
      </div>
      <button className="btn mt-3" onClick={() => onFixCode(focus)}>
        Go to line {focus.line}
      </button>
    </figure>
  );
}

/** The place for step-by-step playback. The runs are recorded, the player is not built yet. */
function Playback({ runs }: { runs: NonNullable<Report["runs"]> }) {
  return (
    <section
      aria-labelledby="playback-title"
      className="rounded-lg border border-dashed border-edge p-5 sm:p-6"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-x-6">
        <h2 id="playback-title" className="text-xl font-semibold">
          Watch all three run
        </h2>
        <p className="text-warning">Not ready yet</p>
      </div>
      <p className="mt-1 max-w-[70ch] text-soft">
        Every step for <code className="font-mono">{list(runs.input.a)}</code> is already recorded.
        Side-by-side playback will appear here.
      </p>
      <div className="mt-5 grid gap-3 sm:grid-cols-3">
        {ORDER.map((version) => (
          <p
            key={version}
            className={`flex justify-between gap-3 border-t-2 pt-3 sm:min-h-24 ${VERSIONS[version].rule}`}
          >
            <span className={VERSIONS[version].text}>{VERSIONS[version].name}</span>
            <span className="text-soft tabular-nums">
              {Math.max(0, runs[version].result.steps.length - 1)} steps
            </span>
          </p>
        ))}
      </div>
    </section>
  );
}
