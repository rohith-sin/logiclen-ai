import exampleLogic from "./fixtures/example-logic.json";
import type { Logic, StepName, Version } from "./types";

/** Each version keeps its name and colour everywhere. */
export const VERSIONS: Record<Version, { name: string; text: string; rule: string }> = {
  expected: { name: "Expected logic", text: "text-expected", rule: "border-expected" },
  intended: { name: "Your thinking", text: "text-thinking", rule: "border-thinking" },
  code: { name: "Your code", text: "text-code", rule: "border-code" },
};

export const STEPS: { name: StepName; label: string }[] = [
  { name: "initialisation", label: "Before the loop" },
  { name: "loop_start", label: "Loop starts at" },
  { name: "loop_end_condition", label: "Loop runs while" },
  { name: "comparison", label: "Each time, check" },
  { name: "update", label: "If true, do" },
  { name: "output", label: "At the end" },
];

export const stepLabel = (name: StepName) => STEPS.find((step) => step.name === name)!.label;

export const LANGUAGES = [
  { code: "te-IN", name: "Telugu, Telugu-English" },
  { code: "ta-IN", name: "Tamil" },
  { code: "hi-IN", name: "Hindi" },
  { code: "en-IN", name: "English" },
  { code: "", name: "Detect for me" },
];

/** A student with the right idea whose loop stops one element early. */
export const EXAMPLE = {
  explanation:
    "Modati element ni max lo pettukuntanu. Tarvata index 1 nundi n-1 varaku velli, " +
    "prathi element max kanna pedda ga unte max ni aa element tho update chestanu. " +
    "Chivariki max print chestanu.",
  code: `int max = a[0];

for (int i = 1; i < n-1; i++)
{
    if (a[i] > max)
        max = a[i];
}

printf("%d", max);
`,
  /** What Sarvam 105B really answered for this explanation. Used only when it cannot answer now. */
  savedLogic: exampleLogic as Logic,
};

/** Problems planned for LogicLens that cannot be opened yet. */
export const UPCOMING = [
  "Second-largest distinct element",
  "Linear search",
  "Binary search",
  "Bubble sort",
];
