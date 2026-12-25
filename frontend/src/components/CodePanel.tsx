import { Code2, LoaderCircle, Play } from "lucide-react";
import { lazy, Suspense, useState } from "react";
import { parseInput } from "../parseInput";
import type { Focus } from "./CodeEditor";
import type { CodeProblem, Execution } from "../types";

const CodeEditor = lazy(() => import("./CodeEditor"));

interface Props {
  code: string;
  problems: CodeProblem[];
  focus: Focus | null;
  result: Execution | null;
  running: boolean;
  locked: boolean;
  error: string | null;
  /** The test input when the panel opens. */
  input: number[];
  onCode: (code: string) => void;
  onInput: (input: number[]) => void;
  onRun: (input: number[]) => void;
}

export function CodePanel(props: Props) {
  const { code, problems, focus, result, running, locked, error } = props;
  const [text, setText] = useState(props.input.join(", "));
  const input = parseInput(text);
  const wrong = typeof input === "string" ? input : null;
  const failure = result?.runtime_error;

  return (
    <section aria-labelledby="code-title" className="flex flex-col overflow-hidden bg-panel lg:min-h-0 lg:rounded-lg lg:border lg:border-line">
      <header className="flex h-12 shrink-0 items-center justify-between border-b-2 border-code px-4">
        <h2 id="code-title" className="flex items-center gap-2 text-[16px] font-semibold">
          <Code2 size={18} className="text-code" aria-hidden />
          Your code
        </h2>
        <span className="text-[13px] text-soft">
          <span className="max-lg:hidden">Ctrl+M, then Tab leaves the editor</span>
        </span>
      </header>

      <div className="relative h-72 lg:h-auto lg:min-h-0 lg:flex-1">
        <Suspense fallback={<p className="p-4 text-soft">Opening the editor…</p>}>
          <CodeEditor
            value={code}
            onChange={props.onCode}
            problems={problems}
            focus={focus}
            readOnly={locked}
          />
        </Suspense>
        {!code.trim() && (
          <div className="pointer-events-none absolute top-3 right-4 left-[4.4rem] max-w-[46ch] text-soft">
            <p className="leading-[22px]">Write your C code here.</p>
            <p className="mt-3">
              <code className="font-mono text-[14px] text-ink">a</code> and{" "}
              <code className="font-mono text-[14px] text-ink">n</code> already hold the input. Print
              your answer with <code className="font-mono text-[14px] text-ink">printf</code>.
            </p>
            <p className="mt-2">
              You can use int, arrays, if, for and while. A main function is optional.
            </p>
          </div>
        )}
      </div>

      {(problems.length > 0 || result || error) && (
        <div role="status" className="max-h-36 shrink-0 overflow-y-auto border-t border-line px-4 py-3">
          {error && <p className="text-error">{error}</p>}
          {problems.map((problem, index) => (
            <p key={index} className="text-error">
              {problem.line ? `Line ${problem.line}: ` : ""}
              {problem.message}
            </p>
          ))}
          {result && result.status !== "code_error" && (
            <>
              <p className="text-soft">{result.output ? "Your code printed" : "Your code printed nothing."}</p>
              {result.output && <pre className="font-mono whitespace-pre-wrap">{result.output}</pre>}
              {failure && (
                <p className="text-error">
                  {failure.line ? `Line ${failure.line}: ` : ""}
                  {failure.message}
                </p>
              )}
            </>
          )}
        </div>
      )}

      <footer className="flex min-h-16 shrink-0 flex-wrap items-center gap-3 border-t border-line px-4 py-3">
        <label className="flex min-w-0 flex-1 basis-52 items-center gap-2">
          <span className="shrink-0 text-soft">Test input</span>
          <input
            className="field min-w-0 font-mono text-[14px]"
            value={text}
            aria-invalid={Boolean(wrong)}
            aria-describedby={wrong ? "input-error" : undefined}
            onChange={(event) => {
              setText(event.target.value);
              const next = parseInput(event.target.value);
              if (typeof next !== "string") props.onInput(next);
            }}
          />
        </label>
        <button
          className="btn"
          disabled={locked || running || Boolean(wrong)}
          onClick={() => typeof input !== "string" && props.onRun(input)}
        >
          {running ? (
            <LoaderCircle size={16} className="animate-spin" aria-hidden />
          ) : (
            <Play size={15} className="text-code" fill="currentColor" aria-hidden />
          )}
          Run code
        </button>
        {wrong && (
          <p id="input-error" className="basis-full text-warning">
            {wrong}
          </p>
        )}
      </footer>
    </section>
  );
}
