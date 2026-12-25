import type { CodeProblem } from "../types";
import type { Focus } from "./CodeEditor";

interface Props {
  value: string;
  onChange: (value: string) => void;
  problems: CodeProblem[];
  focus: Focus | null;
  readOnly: boolean;
}

/** Used when the full editor cannot be downloaded, so that code can still be written. */
export default function PlainEditor({ value, onChange, problems, focus, readOnly }: Props) {
  const line = problems[0]?.line ?? focus?.line;
  return (
    <div className="flex h-full flex-col">
      <textarea
        aria-label="Your C code"
        className="min-h-0 w-full flex-1 resize-none bg-panel py-3 pr-4 pl-[4.4rem] font-mono text-[14px] leading-[22px]"
        spellCheck={false}
        value={value}
        readOnly={readOnly}
        onChange={(event) => onChange(event.target.value)}
      />
      {line && <p className="px-4 pb-2 text-warning">Look at line {line}.</p>}
    </div>
  );
}
