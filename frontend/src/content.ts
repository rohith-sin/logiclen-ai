import examples from "./fixtures/examples.json";
import type { Logic, Version } from "./types";

/** Each version keeps its name and colour everywhere. */
export const VERSIONS: Record<Version, { name: string; text: string; rule: string }> = {
  expected: { name: "Expected logic", text: "text-expected", rule: "border-expected" },
  intended: { name: "Your thinking", text: "text-thinking", rule: "border-thinking" },
  code: { name: "Your code", text: "text-code", rule: "border-code" },
};

export const LANGUAGES = [
  { code: "te-IN", name: "Telugu, Telugu-English" },
  { code: "ta-IN", name: "Tamil" },
  { code: "hi-IN", name: "Hindi" },
  { code: "en-IN", name: "English" },
  { code: "", name: "Detect for me" },
];

export interface Example {
  explanation: string;
  code: string;
  /** What Sarvam 105B really answered for this explanation. Used only when it cannot answer now. */
  savedLogic: Logic;
}

/** For each problem, a student with the right idea whose code has one mistake. */
export const EXAMPLES = examples as unknown as Record<string, Example>;
