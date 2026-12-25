// The parts of the backend's responses that the interface uses.

export type StepName =
  | "initialisation"
  | "loop_start"
  | "loop_end_condition"
  | "comparison"
  | "update"
  | "output"
  | "after_match"
  | "not_found"
  | "second_start"
  | "second_comparison"
  | "second_update"
  | "low_start"
  | "high_start"
  | "middle"
  | "direction"
  | "direction_true"
  | "direction_false"
  | "outer_start"
  | "outer_condition"
  | "inner_start"
  | "inner_condition"
  | "early_stop";

/** The values a problem's program starts with. */
export type Input = { a: number[] } & Record<string, number | number[]>;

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

/** Each problem has its own steps. See `Problem.steps`. */
export type Logic = Partial<Record<StepName, LogicStep>> & { ambiguities: Question[] };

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

/** The part of an algorithm that is wrong. */
export type Area = "loop" | "start" | "comparison" | "update" | "output" | "other";

export interface Explanation {
  cause: string;
  example: string;
  scope: string;
  line: number | null;
  expression: string | null;
  area: Area;
}

export interface Tally {
  passed: number;
  tested: number;
}

export interface Finding {
  kind: "conceptual" | "implementation";
  input: Input;
  expected_output: string;
  intended_output: string;
  code_output: string;
  divergence: {
    kind: 
      | "not_checked"
      | "different_answer"
      | "different_range"
      | "different_array"
      | "runtime_error"
      | "never_ends"
      | "output";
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
  input: Input;
  runs: Record<
    Version,
    {
      source: string;
      result: Execution;
      answer: string | null;
      index: string | null;
      /** Variables that point into the array. */
      pointers: string[];
      /** Binary search only: the variables at both ends of the range. */
      range: string[];
    }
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

export type LanguageCode =
  | "te-IN"
  | "ta-IN"
  | "hi-IN"
  | "kn-IN"
  | "ml-IN"
  | "mr-IN"
  | "bn-IN"
  | "gu-IN"
  | "pa-IN"
  | "od-IN"
  | "en-IN";

export interface Feedback {
  language: LanguageCode;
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
  runs: ({ input: Input } & Record<Version, { result: Execution }>) | null;
  assumptions: string[];
  inputs_tested: number;
  intended_tally: Tally | null;
  code_tally: Tally | null;
  questions: Question[];
  code_errors: CodeProblem[];
}

export interface InputSpec {
  name: string;
  kind: "array" | "int";
  length_name: string | null;
  max_length: number;
  smallest: number;
  largest: number;
  increasing: boolean;
}

export interface LogicStepSpec {
  name: StepName;
  label: string;
  question: string;
  optional: boolean;
}

/** What kind of algorithm it is, which decides how its runs are drawn. */
export type Shape = "scan" | "collect" | "find" | "two_best" | "halving" | "sort";

export interface Problem {
  id: string;
  title: string;
  statement: string;
  constraints: string[];
  /** The part of the library that lists it. */
  concept: string;
  difficulty: "Easy" | "Medium" | "Hard";
  /** The kinds of mistake that are easy to make in it. */
  practises: Area[];
  topics: string[];
  shape: Shape;
  steps: LogicStepSpec[];
  inputs: InputSpec[];
  variables: Record<string, string>;
  example: Input;
  example_output: string;
  more_examples: { input: Input; output: string; note: string }[];
}
