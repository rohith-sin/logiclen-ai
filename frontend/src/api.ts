import type {
  Execution,
  Feedback,
  LanguageCode,
  Finding,
  Input,
  Logic,
  MistakeIdeas,
  Problem,
  Replay,
  Report,
  Transcript,
} from "./types";

const BASE = import.meta.env.VITE_API_URL ?? "";

/** An error whose message can be shown to the student. */
export class ApiError extends Error {}

/** Longer than the server ever works on one request. */
const PATIENCE_MS = 120_000;

async function call<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${BASE}/api/v1${path}`, { ...options, signal: AbortSignal.timeout(PATIENCE_MS) });
  } catch (error) {
    if (error instanceof DOMException && error.name === "TimeoutError") {
      throw new ApiError("The server took too long to answer. Try again.");
    }
    throw new ApiError("The LogicLens server could not be reached. Check your connection.");
  }
  const body = await response.json().catch(() => null);
  if (!response.ok || body === null) {
    throw new ApiError(
      typeof body?.detail === "string" ? body.detail : "The server had a problem. Try again.",
    );
  }
  return body as T;
}

const post = <T>(path: string, body: unknown) =>
  call<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

export const getProblems = () => call<Problem[]>("/problems");

/** The host refuses larger requests before our server can explain why. */
export const MAX_RECORDING_BYTES = 4 * 1024 * 1024;

export const transcribe = async (audio: Blob, language: string) => {
  if (audio.size > MAX_RECORDING_BYTES) {
    throw new ApiError("This recording is over 4 MB. Record a shorter one.");
  }
  return call<Transcript>(`/transcriptions${language ? `?language=${language}` : ""}`, {
    method: "POST",
    headers: { "Content-Type": audio.type || "application/octet-stream" },
    body: audio,
  });
};

export const readLogic = (problem_id: string, explanation: string) =>
  post<{ intended_algorithm: Logic }>("/intent", { problem_id, explanation }).then(
    (body) => body.intended_algorithm,
  );

export const runCode = (problem_id: string, code: string, input: Input) =>
  post<Execution>("/execute", { problem_id, code, input });

export const analyse = (problem_id: string, intended_algorithm: Logic, code: string) =>
  post<Report>("/compare", { problem_id, intended_algorithm, code, confirmed: true });

export const replay = (problem_id: string, intended_algorithm: Logic, code: string, input: Input) =>
  post<Replay>("/replay", { problem_id, intended_algorithm, code, confirmed: true, input });

/** The server compares again, so only a real report can be classified or spoken. */
export const findIdeas = (
  problem_id: string,
  intended_algorithm: Logic,
  code: string,
  explanation: string,
) =>
  post<{ mistakes: MistakeIdeas[] }>("/misconceptions", {
    problem_id,
    intended_algorithm,
    code,
    explanation: explanation.trim().slice(0, 2000),
    confirmed: true,
  }).then((body) => body.mistakes);

export const speak = (
  problem_id: string,
  intended_algorithm: Logic,
  code: string,
  kind: Finding["kind"],
  language: LanguageCode,
  idea: string | null,
) =>
  post<Feedback>("/feedback", {
    problem_id,
    intended_algorithm,
    code,
    kind,
    language,
    idea,
    confirmed: true,
  });
