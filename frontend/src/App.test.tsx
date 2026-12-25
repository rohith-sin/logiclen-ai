import { render, screen, within, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { App } from "./App";
import { MAX_RECORDING_BYTES, transcribe } from "./api";
import { EXAMPLES } from "./content";
import problems from "./fixtures/problems.json";
import { drafts } from "./drafts";
import { clearProgress, getAttempts } from "./progress";
import type { Logic, Problem, Report } from "./types";

// Monaco needs a real browser. A plain text box stands in for it here.
vi.mock("./components/CodeEditor", () => ({
  default: ({ value, onChange, readOnly, focus }: Record<string, any>) => (
    <textarea
      aria-label="Your C code"
      data-line={focus?.line}
      value={value}
      readOnly={readOnly}
      onChange={(event) => onChange(event.target.value)}
    />
  ),
}));

const said = (expression: string) => ({ evidence: "said", status: "stated" as const, expression });
const LOGIC: Logic = {
  initialisation: said("max = a[0]"),
  loop_start: said("i = 1"),
  loop_end_condition: said("i <= n - 1"),
  comparison: said("a[i] > max"),
  update: said("max = a[i]"),
  output: said("print(max)"),
  ambiguities: [],
};
const UNCLEAR: Logic = {
  ...LOGIC,
  comparison: { evidence: null, status: "missing", expression: null },
  ambiguities: [
    { step: "comparison", reason: "not_specified", question: "What exact condition do you check for each element?", readings: [] },
  ],
};
const REPORT: Report = {
  verdict: "implementation",
  summary: "Your intended logic passed all 568 tested inputs, but your code failed 141 of them.",
  findings: [
    {
      kind: "implementation",
      input: { a: [1, 2] },
      expected_output: "2",
      intended_output: "2",
      code_output: "1",
      steps_to_review: [],
      explanation: {
        cause: "Your loop stops before the final element.",
        example: "On input [1, 2], index 1 is skipped because i < n - 1 is 1 < 1, which is false.",
        scope: "Your code and your logic differed on 141 of the 568 tested inputs.",
        line: 3,
        expression: "i < n - 1",
        area: "loop",
      },
      divergence: {
        kind: "not_checked",
        element: 1,
        baseline: "intended",
        other: "code",
        baseline_at: { step: 6, line: 2, answer: 2 },
        other_at: { step: 3, line: 3, answer: 1 },
        message: "Your code never checks a[1].",
      },
    },
  ],
  runs: null,
  assumptions: ["i goes up by 1 after each round."],
  inputs_tested: 568,
  intended_tally: { passed: 568, tested: 568 },
  code_tally: { passed: 427, tested: 568 },
  questions: [],
  code_errors: [],
};
const PROBLEM = (problems as unknown as Problem[])[0]!;

const EXAMPLE = EXAMPLES["largest-element"]!;

let replies: Record<string, unknown[]>;
let sent: { path: string; body: any }[];

beforeEach(() => {
  localStorage.clear();
  clearProgress();
  drafts.clear();
  sent = [];
  replies = { "/problems": [[PROBLEM]] };
  vi.stubGlobal("fetch", async (url: string, options?: RequestInit) => {
    const path = url.replace("/api/v1", "").split("?")[0]!;
    if (typeof options?.body === "string") sent.push({ path, body: JSON.parse(options.body) });
    const queue = replies[path] ?? [];
    const reply = queue.length > 1 ? queue.shift() : queue[0];
    if (reply instanceof Response) return reply;
    if (reply === undefined) throw new TypeError("network");
    return Response.json(reply);
  });
});
afterEach(() => vi.unstubAllGlobals());

async function open(hash = "#/solve/largest-element") {
  window.location.hash = hash;
  render(<App />);
  await screen.findByRole("heading", { name: "Your thinking" });
  return userEvent.setup();
}
const button = (name: string | RegExp) => screen.getByRole("button", { name });
const explain = async (user: ReturnType<typeof userEvent.setup>) => {
  await user.type(screen.getByLabelText(/Explain how you would solve it/), "first is max");
  await user.click(button("Read my logic"));
};

test("Try example runs the whole flow and opens the report", async () => {
  replies["/intent"] = [{ intended_algorithm: LOGIC }];
  replies["/compare"] = [REPORT];
  await open("#/solve/largest-element/example");
  expect(await screen.findByRole("heading", { name: REPORT.summary }, { timeout: 15000 })).toBeTruthy();
  expect(screen.getByText("Your loop stops before the final element.")).toBeTruthy();
  // The visualiser asks for its data just after the report appears.
  await waitFor(() =>
    expect(sent.map((request) => request.path)).toEqual(["/intent", "/compare", "/misconceptions", "/replay"]),
  );
  expect(sent[1]!.body).toMatchObject({ code: EXAMPLE.code, confirmed: true });
  // An example is not the student's own work.
  expect(screen.getByText(/not added to your progress/)).toBeTruthy();
  expect(getAttempts()).toEqual([]);
}, 20000);

test("Try example still compares when the Sarvam allowance is used up, and says so", async () => {
  const usedUp = { detail: "LogicLens has used its Sarvam AI allowance for today.", code: "daily_limit_reached" };
  for (const path of ["/intent", "/misconceptions", "/feedback"]) {
    replies[path] = [0, 1].map(() => Response.json(usedUp, { status: 503 }));
  }
  replies["/compare"] = [REPORT];
  await open("#/solve/largest-element/example");
  expect(await screen.findByRole("heading", { name: REPORT.summary }, { timeout: 15000 })).toBeTruthy();
  expect(screen.getByText(/this example uses the logic it read earlier/)).toBeTruthy();
  const compared = sent.find((request) => request.path === "/compare")!;
  expect(compared.body.intended_algorithm).toEqual(EXAMPLE.savedLogic);

  await userEvent.click(button("Hear it explained"));
  expect(await screen.findByText(usedUp.detail)).toBeTruthy();
}, 20000);

test("an example that Sarvam has not read says that a person wrote its logic", async () => {
  replies["/problems"] = [problems];
  replies["/intent"] = [0, 1].map(() => Response.json({ detail: "Used up." }, { status: 503 }));
  replies["/compare"] = [REPORT];
  await open("#/solve/sum-of-array/example");
  expect(await screen.findByRole("heading", { name: REPORT.summary }, { timeout: 15000 })).toBeTruthy();
  expect(screen.getByText(/this example uses logic that was written by hand/)).toBeTruthy();
  expect(screen.queryByText(/it read earlier/)).toBeNull();
}, 20000);

test("the saved answer is never used for a student's own explanation", async () => {
  replies["/intent"] = [Response.json({ detail: "Used up for today." }, { status: 503 })];
  const user = await open();
  await explain(user);
  expect(await screen.findByText("Used up for today.")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Yes, this is my logic" })).toBeNull();
});

test("a recording over 4 MB is stopped before it is sent", async () => {
  const large = new Blob([new Uint8Array(MAX_RECORDING_BYTES + 1)], { type: "audio/webm" });
  await expect(transcribe(large, "")).rejects.toThrow("over 4 MB");
});

test("analysis needs confirmed logic and code, and edits undo both", async () => {
  replies["/intent"] = [{ intended_algorithm: LOGIC }];
  replies["/compare"] = [REPORT];
  const user = await open();
  const analyse = () => button("Analyse logic") as HTMLButtonElement;
  expect(analyse().disabled).toBe(true);
  await user.type(await screen.findByLabelText("Your C code"), "int x;");
  await explain(user);
  await screen.findByText("i <= n - 1");
  expect(analyse().disabled).toBe(true); // read, but not confirmed
  await user.click(button("Yes, this is my logic"));
  expect(analyse().disabled).toBe(false);

  await user.click(analyse());
  await user.click(await screen.findByRole("button", { name: "Fix my code and retry" }));
  expect((await screen.findByLabelText("Your C code")).dataset.line).toBe("3");
  expect(button("Open report")).toBeTruthy();
  await user.type(screen.getByLabelText("Your C code"), "y");
  expect(screen.queryByRole("button", { name: "Open report" })).toBeNull();

  await user.click(button("Change"));
  expect(analyse().disabled).toBe(true);
});

test("a missing step is asked about, and the answer joins the student's own words", async () => {
  replies["/intent"] = [{ intended_algorithm: UNCLEAR }, { intended_algorithm: LOGIC }];
  const user = await open();
  await explain(user);
  const question = await screen.findByLabelText("What exact condition do you check for each element?");
  expect(screen.queryByRole("button", { name: "Yes, this is my logic" })).toBeNull();
  await user.type(question, "if it is bigger");
  await user.click(button("Add my answers"));
  await screen.findByRole("button", { name: "Yes, this is my logic" });
  // Our question must not be sent, or it could be quoted as something the student said.
  expect(sent[1]!.body.explanation).toBe("first is max\nif it is bigger");
});

test("code errors stay in the workspace", async () => {
  replies["/execute"] = [
    { status: "code_error", output: "", runtime_error: null, code_errors: [{ code: "syntax_error", message: "Syntax error before int.", line: 2 }] },
  ];
  const user = await open();
  await user.click(button("Run code"));
  expect(await screen.findByText(/Line 2: Syntax error before int/)).toBeTruthy();
});

test("server messages and lost connections are shown", async () => {
  replies["/intent"] = [
    Response.json({ detail: "That was a lot of requests in a short time. Try again in 9 s." }, { status: 429 }),
  ];
  const user = await open();
  await explain(user);
  expect(await screen.findByText(/Try again in 9 s/)).toBeTruthy();
  expect(button("Read my logic")).toBeTruthy(); // the text is kept, so it can be sent again
  delete replies["/execute"];
  await user.click(button("Run code"));
  expect(await screen.findByText(/could not be reached/)).toBeTruthy();
});

test("a wrong test input is explained and cannot be run", async () => {
  const user = await open();
  const input = screen.getByLabelText("Test input");
  await user.clear(input);
  await user.type(input, "3, x");
  expect(screen.getByText('"x" is not a whole number.')).toBeTruthy();
  expect((button("Run code") as HTMLButtonElement).disabled).toBe(true);
});

test("two mistakes are explained apart, and fixing the logic keeps the code", async () => {
  const wrong = REPORT.findings[0]!;
  replies["/intent"] = [{ intended_algorithm: LOGIC }];
  replies["/compare"] = [
    {
      ...REPORT,
      verdict: "both",
      findings: [
        {
          ...wrong,
          kind: "conceptual",
          input: { a: [1] },
          steps_to_review: ["initialisation"],
          explanation: { ...wrong.explanation, cause: "Your logic never reads the first element." },
          divergence: { ...wrong.divergence, baseline: "expected", other: "intended", element: 0 },
        },
        wrong,
      ],
    },
  ];
  const user = await open();
  await user.type(await screen.findByLabelText("Your C code"), "int x;");
  await explain(user);
  await user.click(await screen.findByRole("button", { name: "Yes, this is my logic" }));
  await user.click(button("Analyse logic"));
  expect(await screen.findByText(/Each one is shown on its own input/)).toBeTruthy();
  expect(screen.getByText("Your logic never reads the first element.")).toBeTruthy();
  expect(screen.getByText("Your loop stops before the final element.")).toBeTruthy();

  await user.click(button("Fix my logic and retry"));
  const box = await screen.findByLabelText<HTMLTextAreaElement>(/Explain how you would solve it/);
  expect(box.value).toBe("first is max");
  expect((await screen.findByLabelText<HTMLTextAreaElement>("Your C code")).value).toBe("int x;");
});

test("progress follows the work", async () => {
  replies["/intent"] = [{ intended_algorithm: LOGIC }];
  const user = await open();
  const current = () =>
    within(screen.getByRole("list", { name: "Progress" }))
      .getAllByRole("listitem")
      .find((item) => item.getAttribute("aria-current") === "step")?.textContent;
  expect(current()).toBe("Explain");
  await explain(user);
  await user.click(await screen.findByRole("button", { name: "Yes, this is my logic" }));
  expect(current()).toBe("Code");
  await user.type(await screen.findByLabelText("Your C code"), "int x;");
  expect(current()).toBe("Analyse");
});

test("home opens every problem", async () => {
  replies["/problems"] = [problems];
  window.location.hash = "#/";
  render(<App />);
  const link = await screen.findByRole("link", { name: "Solve Largest Element in an Array" });
  expect(link.getAttribute("href")).toBe("#/solve/largest-element");
  expect(screen.getAllByRole("link", { name: /^Solve / })).toHaveLength(problems.length);
  expect(screen.getByText(/\[2, 5, 8, 12, 16, 23\], target 23/)).toBeTruthy();
  expect(screen.queryByText("Not ready yet")).toBeNull();
  expect(within(screen.getByRole("navigation")).getByText(/You are a guest/)).toBeTruthy();
});

const CLIP = {
  language: "te-IN",
  text: "మీ loop ముందే ఆగిపోతుంది. `i < n - 1` false.",
  english: "Your loop stops. `i < n - 1` is false.",
  voice: "kavitha_te_conversation",
  media_type: "audio/mpeg",
  audio: "c291bmQ=",
};
const IDEA = { idea: "loop_end", title: "Where the loop ends", thought: "They look alike.", question: "What is the last value of `i`?", probability: 0.847 };

async function openReport() {
  replies["/intent"] = [{ intended_algorithm: LOGIC }];
  replies["/compare"] = [REPORT];
  const user = await open();
  await user.type(await screen.findByLabelText("Your C code"), "int x;");
  await explain(user);
  await user.click(await screen.findByRole("button", { name: "Yes, this is my logic" }));
  await user.click(button("Analyse logic"));
  await screen.findByRole("heading", { name: REPORT.summary });
  return user;
}

test("a likely reason is shown as a suggestion, and the spoken question follows it", async () => {
  const play = vi.spyOn(HTMLMediaElement.prototype, "play").mockResolvedValue();
  replies["/misconceptions"] = [{ mistakes: [{ kind: "implementation", likely: true, suggestions: [IDEA] }] }];
  replies["/feedback"] = [CLIP, { ...CLIP, language: "en-IN", text: CLIP.english }];
  const user = await openReport();
  const reason = within(await screen.findByRole("region", { name: "Why it may have happened" }));
  expect(reason.getByText("85% sure")).toBeTruthy();
  expect(reason.getByText(/did not decide anything else/)).toBeTruthy();

  await user.click(button("Hear it explained"));
  expect((await screen.findByText(/ఆగిపోతుంది/)).getAttribute("lang")).toBe("te-IN");
  expect(screen.getByText(/trust the English above/)).toBeTruthy();
  expect(play).toHaveBeenCalledTimes(1);
  expect(sent.at(-1)).toMatchObject({
    path: "/feedback",
    body: { kind: "implementation", language: "te-IN", idea: "loop_end", confirmed: true },
  });

  await user.selectOptions(screen.getByLabelText("Language of the spoken explanation"), "en-IN");
  expect(screen.queryByText(/ఆగిపోతుంది/)).toBeNull(); // not left under the new language
  await user.click(button("Hear it explained"));
  await screen.findByText("Spoken by Sarvam AI.");
  play.mockRestore();
});

test("the report is complete when Prism and the voice are not available", async () => {
  replies["/feedback"] = [Response.json({ detail: "The speech service failed. Try again." }, { status: 502 })];
  const user = await openReport();
  expect(screen.queryByRole("region", { name: "Why it may have happened" })).toBeNull();
  await user.click(button("Hear it explained"));
  expect(await screen.findByText("The speech service failed. Try again.")).toBeTruthy();
  expect(screen.getByText("Your loop stops before the final element.")).toBeTruthy();
});

test("an unsure answer is shown as two possible reasons", async () => {
  replies["/misconceptions"] = [
    { mistakes: [{ kind: "implementation", likely: false, suggestions: [{ ...IDEA, probability: 0.6 }, { ...IDEA, idea: "slip", title: "Perhaps only a slip", probability: 0.3 }] }] },
  ];
  await openReport();
  expect(await screen.findByRole("heading", { name: "Two possible reasons" })).toBeTruthy();
  expect(screen.getByText("Perhaps only a slip")).toBeTruthy();
});

test("a problem with two inputs sends both and explains a wrong one", async () => {
  replies["/problems"] = [problems];
  replies["/execute"] = [{ status: "completed", output: "1", code_errors: [], runtime_error: null, steps: [] }];
  const user = await open("#/solve/binary-search");
  expect(screen.getByText("1 to 30 elements, sorted from smallest to largest")).toBeTruthy();
  const array = screen.getByLabelText("Test input");
  const target = screen.getByLabelText("Test input: target");
  await user.clear(target);
  expect(screen.getByText("Target: Enter at least one number.")).toBeTruthy();
  await user.type(target, "7");
  await user.clear(array);
  await user.type(array, "7, 3");
  expect(screen.getByText(/sorted from smallest to largest, with no repeats/)).toBeTruthy();
  await user.clear(array);
  await user.type(array, "3, 7");
  await user.click(button("Run code"));
  expect(sent.at(-1)!.body).toMatchObject({ problem_id: "binary-search", input: { a: [3, 7], target: 7 } });
});

test("each problem shows its own steps, and an optional one only if it was said", async () => {
  replies["/problems"] = [problems];
  const saved = EXAMPLES["bubble-sort"]!.savedLogic;
  replies["/intent"] = [{ intended_algorithm: saved }];
  const user = await open("#/solve/bubble-sort");
  await explain(user);
  expect(await screen.findByText("Outer loop runs while")).toBeTruthy();
  expect(screen.getByText("swap(a[j], a[j + 1])")).toBeTruthy();
  expect(screen.queryByText("Stop early")).toBeNull();
});

test("every problem has an example of its own", () => {
  expect(Object.keys(EXAMPLES).sort()).toEqual(problems.map((p) => p.id).sort());
});

test("an own attempt reaches the dashboard, the mistake memory and the achievements", async () => {
  replies["/misconceptions"] = [{ mistakes: [{ kind: "implementation", likely: true, suggestions: [IDEA] }] }];
  const user = await openReport();
  expect(screen.getByText("+30 XP")).toBeTruthy(); // practised today, and explained correctly
  await waitFor(() => expect(getAttempts()[0]!.mistakes[0]!.idea).toBe(IDEA.title));

  const go = async (page: string, title: string) => {
    window.location.hash = `#/${page}`;
    return screen.findByRole("heading", { level: 1, name: title });
  };
  await go("", "Welcome back");
  expect(screen.getByRole("link", { name: "Try it again" }).getAttribute("href")).toBe("#/solve/largest-element");
  expect(screen.getByText("Problems solved").nextSibling!.textContent).toContain("0 of 1");
  expect(screen.getByText("Attempts without a mistake").nextSibling!.textContent).toContain("0 of 1 (0%)");
  expect(screen.getByText("Loop boundaries")).toBeTruthy();

  await go("mistakes", "Mistake memory");
  expect(screen.getAllByText(REPORT.findings[0]!.explanation.cause).length).toBeGreaterThan(0);
  expect(screen.getByText(/Possible reason: where the loop ends/)).toBeTruthy();

  await go("achievements", "Achievements");
  expect(screen.getByText(/of 6 reached/).textContent).toMatch(/^1 of 6/); // the only problem was explained

  await go("mistakes", "Mistake memory");
  await user.click(button("Clear my history"));
  await user.click(button("Keep it"));
  expect(getAttempts()).toHaveLength(1);
  await user.click(button("Clear my history"));
  await user.click(button("Clear everything"));
  expect(await screen.findByText("Nothing to remember yet")).toBeTruthy();
  expect(getAttempts()).toEqual([]);
});

test("chosen languages are remembered", async () => {
  window.location.hash = "#/settings";
  const { unmount } = render(<App />);
  const user = userEvent.setup();
  await user.selectOptions(await screen.findByLabelText(/You explain in/), "ta-IN");
  await user.selectOptions(screen.getByLabelText(/Mistakes are explained aloud in/), "kn-IN");
  unmount();
  render(<App />);
  expect((await screen.findByLabelText<HTMLSelectElement>(/You explain in/)).value).toBe("ta-IN");
  expect(screen.getByLabelText<HTMLSelectElement>(/Mistakes are explained aloud in/).value).toBe("kn-IN");
});

test("every page opens without any progress", async () => {
  replies["/problems"] = [problems];
  render(<App />);
  for (const [page, title] of [["mistakes", "Mistake memory"], ["achievements", "Achievements"], ["settings", "Settings"]]) {
    window.location.hash = `#/${page}`;
    expect(await screen.findByRole("heading", { level: 1, name: title })).toBeTruthy();
  }
  expect(screen.queryByText("Clear my history")).toBeNull();
});

test("own work is still there after leaving, and after the example", async () => {
  replies["/intent"] = [{ intended_algorithm: LOGIC }];
  replies["/compare"] = [REPORT];
  const user = await open();
  await user.type(await screen.findByLabelText("Your C code"), "int mine;");
  await user.type(screen.getByLabelText(/Explain how you would solve it/), "my own words");
  await user.click(button("Leave the workspace"));
  await screen.findByRole("link", { name: "Settings" });
  window.location.hash = "#/solve/largest-element";
  expect((await screen.findByLabelText<HTMLTextAreaElement>("Your C code")).value).toBe("int mine;");

  await user.click(button("Try example"));
  await screen.findByRole("heading", { name: REPORT.summary }, { timeout: 15000 });
  await user.click(button("Back to my work"));
  expect((await screen.findByLabelText<HTMLTextAreaElement>("Your C code")).value).toBe("int mine;");
  expect(screen.getByLabelText<HTMLTextAreaElement>(/Explain how you would solve it/).value).toBe("my own words");
  expect(screen.queryByRole("button", { name: "Back to my work" })).toBeNull();
}, 20000);

test("refreshing asks first only while there is unfinished work", async () => {
  const asks = () => !window.dispatchEvent(new Event("beforeunload", { cancelable: true }));
  const user = await open();
  expect(asks()).toBe(false);
  await user.type(screen.getByLabelText(/Explain how you would solve it/), "my own words");
  expect(asks()).toBe(true);
});

test("repeated clicks send one request", async () => {
  replies["/intent"] = [{ intended_algorithm: LOGIC }];
  const user = await open();
  await user.type(screen.getByLabelText(/Explain how you would solve it/), "first is max");
  await user.tripleClick(button("Read my logic"));
  await screen.findByText("i <= n - 1");
  expect(sent.filter(({ path }) => path === "/intent")).toHaveLength(1);
});

test("a request without an answer ends with a clear message", async () => {
  vi.stubGlobal("fetch", async () => {
    throw new DOMException("late", "TimeoutError");
  });
  render(<App />);
  expect(await screen.findByText(/took too long to answer/)).toBeTruthy();
});
