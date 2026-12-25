// The parts of the backend's responses that the interface uses.

export type StepName =
  | "initialisation"
  | "loop_start"
  | "loop_end_condition"
  | "comparison"
  | "update"
  | "output";

export interface LogicStep {
  evidence: string | null;
  status: "stated" | "implied" | "missing";
  expression: string | null;
}

export interface Question {
  step: StepName;
  reason: "not_specified" | "multiple_readings" | "unverified_quote" | "cannot_run";
  question: string;
  readings: string[];
}

export type Logic = Record<StepName, LogicStep> & { ambiguities: Question[] };

export interface Transcript {
  transcript: string;
  language_code: string;
  warnings: ("language_mismatch" | "check_carefully")[];
  duration_seconds: number;
}

export interface CodeProblem {
  code: string;
  message: string;
  line: number | null;
}

export interface Condition {
  expression: string;
  result: boolean;
  comparisons: { expression: string; left: number; operator: string; right: number; result: boolean }[];
}

export interface Step {
  step: number;
  line: number | null;
  operation: string;
  expression: string | null;
  variables: Record<string, number | null>;
  arrays: Record<string, (number | null)[]>;
  changes: { name: string; index: number | null; before: number | null; after: number | null }[];
  active_indices: { array: string; index: number; access: "read" | "write" | "invalid" }[];
  condition: Condition | null;
  loops: { line: number; iteration: number }[];
  output: string | null;
  output_length: number;
  error: CodeProblem | null;
}

export interface Execution {
  status: "completed" | "code_error" | "runtime_error" | "limit_exceeded";
  output: string;
  code_errors: CodeProblem[];
  runtime_error: CodeProblem | null;
  steps: Step[];
}

export type Version = "expected" | "intended" | "code";

export interface Moment {
  step: number;
  line: number | null;
  answer: number | null;
}

export interface Explanation {
  cause: string;
  example: string;
  scope: string;
  line: number | null;
  expression: string | null;
}

export interface Tally {
  passed: number;
  tested: number;
}

export interface Finding {
  kind: "conceptual" | "implementation";
  input: { a: number[] };
  expected_output: string;
  intended_output: string;
  code_output: string;
  divergence: {
    kind: "not_checked" | "different_answer" | "runtime_error" | "never_ends" | "output";
    element: number | null;
    baseline: Version;
    other: Version;
    baseline_at: Moment;
    other_at: Moment;
    message: string;
  };
  explanation: Explanation;
  steps_to_review: StepName[];
}

/** One moment of the shared timeline: where each version is in its own trace. */
export interface Frame {
  event: "start" | "check" | "compare" | "update" | "advance" | "output" | "other" | "error";
  element: number | null;
  round: number | null;
  moved: Version[];
  steps: Record<Version, number>;
  answers: Record<Version, number | null>;
}

export interface Split {
  kind: Finding["kind"];
  frame: number;
  divergence: Finding["divergence"];
  cause: string;
  example: string;
  line: number | null;
  expression: string | null;
}

export interface Replay {
  input: { a: number[] };
  runs: Record<
    Version,
    { source: string; result: Execution; answer: string | null; index: string | null }
  >;
  frames: Frame[];
  splits: Split[];
}

/** Wrong ideas that may be behind a mistake, suggested by Sarvam Prism. */
export interface MistakeIdeas {
  kind: Finding["kind"];
  likely: boolean;
  suggestions: {
    idea: string;
    title: string;
    thought: string;
    question: string;
    probability: number;
  }[];
}

export type FeedbackLanguage = "te-IN" | "ta-IN" | "hi-IN" | "en-IN";

export interface Feedback {
  language: FeedbackLanguage;
  /** What is said, with code between backticks. */
  text: string;
  english: string;
  voice: string;
  media_type: string;
  audio: string;
}

export type Verdict =
  | "correct"
  | "conceptual"
  | "implementation"
  | "both"
  | "explanation_differs"
  | "unclear_explanation"
  | "code_cannot_run";

export interface Report {
  verdict: Verdict;
  summary: string;
  findings: Finding[];
  runs: ({ input: { a: number[] } } & Record<Version, { result: Execution }>) | null;
  assumptions: string[];
  inputs_tested: number;
  intended_tally: Tally | null;
  code_tally: Tally | null;
  questions: Question[];
  code_errors: CodeProblem[];
}

export interface Problem {
  id: string;
  title: string;
  statement: string;
  difficulty: "Easy" | "Medium" | "Hard";
  topics: string[];
  inputs: { name: string; kind: "array" | "int"; length_name: string | null }[];
  variables: Record<string, string>;
  example: { a: number[] };
  example_output: string;
}
