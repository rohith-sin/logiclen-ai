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

export interface Execution {
  status: "completed" | "code_error" | "runtime_error" | "limit_exceeded";
  output: string;
  code_errors: CodeProblem[];
  runtime_error: CodeProblem | null;
  steps: unknown[];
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
