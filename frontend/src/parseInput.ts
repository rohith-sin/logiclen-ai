import type { Input, InputSpec, Problem } from "./types";

const ANY: Pick<InputSpec, "max_length" | "smallest" | "largest" | "increasing"> = {
  max_length: 30,
  smallest: -(2 ** 31),
  largest: 2 ** 31 - 1,
  increasing: false,
};

/** Read "3, 5, 2, 9" or "[3 5 2 9]". Returns the numbers or a message to show. */
export function parseInput(text: string, spec = ANY): number[] | string {
  const parts = text.replace(/^\s*\[|\]\s*$/g, "").split(/[\s,]+/).filter(Boolean);
  if (parts.length === 0) return "Enter at least one number.";
  if (parts.length > spec.max_length) return `Enter up to ${spec.max_length} numbers.`;
  const wrong = parts.find((part) => !/^[-+]?\d+$/.test(part));
  if (wrong) return `"${wrong}" is not a whole number.`;
  const numbers = parts.map(Number);
  if (numbers.some((n) => n < ANY.smallest || n > ANY.largest)) return "A number is too big for a C int.";
  if (numbers.some((n) => n < spec.smallest || n > spec.largest)) {
    return `Use numbers from ${spec.smallest} to ${spec.largest}.`;
  }
  if (spec.increasing && numbers.some((n, i) => i > 0 && n <= numbers[i - 1]!)) {
    return "Enter the numbers sorted from smallest to largest, with no repeats.";
  }
  return numbers;
}

/** The text of each input field, by input name. */
export type Fields = Record<string, string>;

export const fieldsOf = (problem: Problem, input: Input): Fields =>
  Object.fromEntries(problem.inputs.map(({ name }) => [name, [input[name] ?? ""].flat().join(", ")]));

/** Read every field of a problem's input. Returns the values or the first message to show. */
export function parseFields(problem: Problem, fields: Fields): Input | string {
  const input: Record<string, number | number[]> = {};
  for (const spec of problem.inputs) {
    const found = parseInput(fields[spec.name] ?? "", spec);
    if (typeof found === "string") return spec.kind === "int" ? `${titled(spec.name)}: ${found}` : found;
    if (spec.kind === "int" && found.length > 1) return `${titled(spec.name)}: enter one number.`;
    input[spec.name] = spec.kind === "int" ? found[0]! : found;
  }
  return input as Input;
}

export const titled = (name: string) => name[0]!.toUpperCase() + name.slice(1);

/** Such as "[2, 5, 8], target 5". */
export const showInput = (input: Input) =>
  Object.entries(input)
    .map(([name, value]) => (Array.isArray(value) ? `[${value.join(", ")}]` : `${name} ${value}`))
    .join(", ");
