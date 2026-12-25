import { titled, type Fields } from "../parseInput";
import type { Problem } from "../types";

interface Props {
  problem: Problem;
  fields: Fields;
  /** Names the array field when there is no visible label. */
  label: string;
  placeholder?: Fields;
  wrong?: string;
  small?: boolean;
  chosen?: boolean;
  onChange: (fields: Fields) => void;
}

/** One text field for each input of the problem. */
export function InputFields({ problem, fields, label, placeholder, wrong, small, chosen, onChange }: Props) {
  return problem.inputs.map(({ name, kind }) => (
    <label key={name} className={`flex min-w-0 items-center gap-2 ${kind === "array" ? "flex-1" : "shrink-0"}`}>
      {kind === "int" && <span className="text-soft">{titled(name)}</span>}
      <input
        className={`field min-w-0 font-mono text-[14px] ${small ? "py-1.5" : ""} ${kind === "int" ? "w-20" : small ? "w-44" : ""} ${chosen ? "border-ink" : ""}`}
        aria-label={kind === "array" ? label : `${label}: ${name}`}
        value={fields[name] ?? ""}
        placeholder={placeholder?.[name]}
        aria-invalid={Boolean(wrong)}
        aria-describedby={wrong}
        onChange={(event) => onChange({ ...fields, [name]: event.target.value })}
      />
    </label>
  ));
}
