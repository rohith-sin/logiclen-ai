# Architecture

How LogicLens works inside. [README.md](README.md) introduces the product and [TESTING.md](TESTING.md) says what has been checked.

## Overview

```mermaid
flowchart TD
    A[Student speaks or types] --> B[Saaras: transcript]
    B --> C{Student corrects the transcript}
    A --> C
    C --> D[Sarvam 105B: structured steps]
    D --> E{Student confirms, or answers questions}
    E --> F[Intended logic]
    G[Student's C code] --> H[Checker: reject unsupported C]
    R[Verified reference] --> I
    F --> I[Restricted interpreter: same inputs for all three]
    H --> I
    I --> J[Comparison engine: verdict, cause, counterexample]
    J --> K[Report and synchronised playback]
    J --> L[Prism: likely reason, a suggestion]
    J --> M[Mayura and Bulbul: spoken explanation]
    K --> N[Progress, kept in the browser]
```

Language models read and explain. They never decide the verdict.

| Folder | What it holds |
| --- | --- |
| `backend/app/execution/` | C checker, interpreter and trace. Knows nothing about Sarvam |
| `backend/app/comparison/` | Reference solutions, test inputs, verdicts, causes and the shared timeline |
| `backend/app/problems/` | The problem catalogue: data only, one file for each concept |
| `backend/app/families.py` | The kinds of algorithm and their properties |
| `backend/app/` | Routes, Sarvam calls, languages, limits |
| `frontend/src/` | Workspace, report, player, dashboard and mistake memory |
| `supabase/usage.sql` | Daily counts and the all-or-nothing budget |

## Problems and families

A problem is data: its statement, steps, inputs and examples. Each one belongs to a **family**, a kind of algorithm such as "one loop that builds up a total".

```mermaid
flowchart LR
    P[Problem: data] --> F[Family: properties]
    F --> E[Engine entry: writer, inputs, explainer]
    K[Known wrong results, optional] --> E
    R[Reference, comparison only] --> E
    E --> V[Verdict, cause and playback]
```

The registry in `comparison/families.py` gives each family a writer that turns steps into C, a list of test inputs and an explainer. Other code asks for properties, such as whether runs are matched by element or by round, so ten problems use six families and no code compares problem names. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to add a problem and when a new family is needed.

## Reading the student's logic

A student might say:

> First element ni maximum ga consider chesi remaining elements anni compare chestha.

They said where they start and which elements they visit. They did not say what they compare for, what they update or what they print. The service records exactly that:

| Step | Recorded | Why |
| --- | --- | --- |
| Initialisation | `max = a[0]` | Stated |
| Loop start | `i = 1` | Implied by "remaining elements anni" |
| Loop end condition | `i < n` | Implied by "remaining elements anni" |
| Comparison, update, output | Missing | Never specified, so the student is asked |

**The student's mistakes are kept, not corrected.** Four things protect this:

- The model is never shown the reference algorithm.
- It must quote the student before writing each step, and the server checks that the quote is in the explanation. If it is not, the student is asked to confirm.
- An operator such as `>`, or the end of a loop, is kept only if the student's words support it.
- Clarification questions have fixed wording, so they cannot hint at the answer.

Every expression is also checked against a small C-like syntax. Malformed model output is retried.

Each problem has its own steps. Linear search asks what happens after a match and when nothing is found; bubble sort asks for both loops, the comparison and the swap. Quotes stay in the student's own script and language.

## Voice input

1. The browser records up to 28 seconds. The server accepts up to 30 seconds and 4 MB.
2. The server checks the recording and converts it to 16 kHz WAV in memory. Recordings are never saved.
3. Saaras transcribes it, keeping English terms such as "index" in English and the rest in its own script.
4. The student reads the transcript and fixes any misheard words. Where "a of i" may have been heard as "if i", the page asks which one was said.
5. Only the confirmed text goes to intent extraction.

Silence, noise and unclear speech are rejected with a message, so the student is never shown words they did not say.

## Running C code

Student code is never compiled or run on the machine. It is parsed with pycparser and run by a small interpreter that supports only the C needed for these problems:

- `int` variables and one-dimensional `int` arrays
- arithmetic, comparison and logical operators, `++`, `--` and assignments such as `+=`
- `if`, `else`, `for`, `while`, `break`, `continue` and `return`
- `printf` with `%d` and `%i`. A number written as text, such as `printf("-1")`, counts as printed too

Anything else is reported with its line number before the code runs. Mistakes are never fixed: a loop that stops too early stops too early.

The interpreter reports errors that real C often hides: reading outside an array, using a variable before it has a value, dividing by zero, and `int` overflow. It stops a program after 5,000 steps, 1,000 rounds of one loop or 2,000 characters of output.

Every step is recorded with the line, the variables and arrays after it, what changed, the array elements used, the result of each condition and the loop round. Each step is a complete snapshot, so playback can go forwards, backwards or straight to any step.

## Comparing

The three versions are run by the same interpreter on the same inputs, from 111 to 568 of them, depending on the problem. The verdict depends on what they do, not on how they look, so a different but correct solution counts as correct.

| Logic described | Code | Verdict |
| --- | --- | --- |
| Right | Right | `correct` |
| Wrong | Does what was described | `conceptual` |
| Right | Wrong | `implementation` |
| Wrong | Wrong in another way | `both` |
| Wrong | Right | `explanation_differs` |
| Has missing or unclear steps | Any | `unclear_explanation` |
| Any | Cannot run | `code_cannot_run` |

For each mistake the report gives:

- the simplest input found that shows it, such as `[1, 2]`
- the cause, such as "Your loop stops before the final element", with the line and condition behind it
- what happened on that input, such as "index 1 is skipped because `i < n - 1` is `1 < 1`, which is false"
- how many of the tested inputs were affected, and what they have in common if there is an exact pattern
- the first point where two versions part, with the step and line in both traces
- for conceptual mistakes, which steps of the logic need another look

Explanations are built from recorded runs. A general cause is stated only when runs on arrays of several lengths show the same thing. Otherwise the report describes that one input. If the thinking and the code are both wrong, each mistake gets its own input where possible, so one does not hide the other.

The report says how many inputs each version passed. It does not claim that a solution is proven right.

No language model takes part in the verdict or the explanations, and the same request always gives the same report. If the logic is unclear, the student is asked first and nothing about the answer is revealed.

Each cause also belongs to one area: loop boundaries, starting values, comparisons, updates or output. The area comes from the kind of step that was blamed, and mistake memory counts it.

## Playing the three runs

The report plays the three runs side by side: the expected logic, the student's thinking and their code. Each panel shows the array, the loop index, the answer so far, the last condition with its numbers, the current line and the output.

- Everything on screen comes from the recorded traces. Nothing is animated from a script.
- The runs are lined up by what they do, not by step number. A scan of the array is matched by element, other loops by round, and a sort by its passes. A version with nothing to do waits, and one that has finished stays visible.
- Playback pauses where a version first goes wrong, marks the condition behind it and says why. Coral marks a mistake in the code and amber a mistake in the thinking, always with a text label.
- A version that takes another route to the same answer is not marked as a mistake.
- The runs can be replayed on the student's test input, on the simplest failing input, or on any input they type.

Keys, while the player has focus: Space plays or pauses, the left and right arrows move one step, Home restarts, D jumps to the difference and F opens full screen. The system setting for reduced motion is respected.

## Likely reasons and speech

The comparison shows what went wrong. Two more steps help the student understand it. Neither can change the verdict.

**A likely reason.** Sarvam Prism reads the student's explanation, confirmed logic and code, and picks from a fixed list of common wrong ideas for that problem, such as counting positions from 1. It returns a calibrated probability for each:

| Prism's best answer | What the student sees |
| --- | --- |
| 75% or more | One reason, marked as a suggestion |
| 40% to 75% | Up to two possible reasons |
| Under 40% | Nothing |

Each reason ends with a question that leads the student back to the mistake without giving the fix. One of them is "perhaps only a slip", because not every mistake comes from a wrong idea.

**A spoken explanation.** The words come from the report, not from a language model. Mayura translates them and Bulbul speaks them, with the text on screen. Conditions such as `i < n - 1` stay as code during translation, and the server checks that every expression and number came back unchanged. If not, it tries once more, and then refuses to speak it. The speech is synthetic.

The same clip is made only once while the server runs, and kept in memory.

## Progress and mistake memory

Nothing about a student is stored on the server. The browser keeps a list of finished attempts: the date, the problem, the result, how many inputs passed, and the kind and cause of each mistake. It does not keep the code, the explanation or any recording.

XP, streaks, achievements, common mistakes and recommendations are worked out from that list each time. An attempt has an id made from the problem, the logic and the code, so refreshing or repeating it adds nothing. Each reward can be earned once for each problem or day. Examples are not counted.

Unfinished work is kept in memory while the page is open, so leaving a problem or playing the example does not lose it. Refreshing the page does, and the browser asks first.

## When something fails

| Failure | What happens |
| --- | --- |
| Sarvam cannot answer, or the budget is used up | Writing and running code still work. Try example uses saved logic, says whether Sarvam or a person wrote it, and compares live |
| Prism or speech cannot answer | The written report is already complete |
| Server cannot be reached, or takes over two minutes | A message, and the work stays on screen |
| Microphone blocked or missing | A message, and typing works |
| The editor cannot be downloaded | A plain text box takes its place |
| Browser storage blocked | Progress lasts until the page is closed |
| Usage database cannot answer | Paid calls are refused. Comparisons still work |

## Request limits

These protect the Sarvam credits. All of them can be changed in `.env`.

| Limit | Default |
| --- | --- |
| Money for Sarvam a day, everyone together | ₹20 on your own computer; a hosted server must set it |
| Calls a day by kind, everyone together | 600 to Sarvam 105B, 600 to Prism, 120 recordings, 80 translations, 80 spoken clips |
| Sarvam 105B calls a minute, everyone together | 40 |
| Sarvam calls a day, one visitor | 80 |
| Explanations and recordings a minute, one visitor | 8 |
| Reasons and spoken explanations a minute, one visitor | 12 |
| Code runs and comparisons, one visitor | 40 a minute and 400 a day |
| Code runs and comparisons a day, everyone together | 3,000 |

Every paid call reserves its estimated price from the day's budget before it is made. Days start at midnight, India time. A model call that is repeated because its answer was unusable is paid for again.

On a hosted server the counts are kept in a Supabase database, so a restart cannot reset them, and paid calls are refused if the database cannot answer. On your own computer they are kept in memory unless you set up Supabase. The limits per minute for one visitor are kept by each server process. Visitors are told apart by address, so people sharing a network share a limit.

When the budget is used up, **Try example** still runs. For the first five problems it uses an earlier real answer from Sarvam 105B, and for the newer five logic written by hand. The screen says which, and the comparison is live.

[DEPLOYMENT.md](DEPLOYMENT.md) explains hosting, the environment variables and what protects the credits.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/v1/transcriptions` | Transcribe a recording for review |
| `POST` | `/api/v1/intent` | Convert a confirmed explanation into the intended algorithm |
| `POST` | `/api/v1/execute` | Run C code and return its trace |
| `POST` | `/api/v1/compare` | Compare confirmed logic and code with the verified solution |
| `POST` | `/api/v1/replay` | Run all three on one input and return their traces on a shared timeline |
| `POST` | `/api/v1/misconceptions` | Suggest which wrong idea may be behind each mistake |
| `POST` | `/api/v1/feedback` | Explain one mistake aloud in the student's language |
| `GET` | `/api/v1/problems` | List the supported problems |
| `GET` | `/api/v1/health` | What is set up, without any values |

Send a recording as the raw request body, with its content type. `language` is optional (see the language table in [README.md](README.md)) and adds a warning if another language is heard:

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/transcriptions?language=te-IN" \
  -H "Content-Type: audio/webm" --data-binary @recording.webm
```

Run C code. The input array and its length are already declared as `a` and `n`:

```json
{
  "problem_id": "largest-element",
  "code": "int max = a[0];\nfor (int i = 1; i < n-1; i++)\n    if (a[i] > max)\n        max = a[i];\nprintf(\"%d\", max);",
  "input": {"a": [3, 5, 2, 9]}
}
```

The output is `5`, because this loop skips the last element. One step of the trace, shortened:

```json
{
  "step": 5,
  "line": 4,
  "operation": "assign",
  "expression": "max = a[i]",
  "variables": {"n": 4, "max": 5, "i": 1},
  "arrays": {"a": [3, 5, 2, 9]},
  "changes": [{"name": "max", "index": null, "before": 3, "after": 5}],
  "active_indices": [{"array": "a", "index": 1, "access": "read", "value": 5}],
  "loops": [{"line": 2, "kind": "for", "iteration": 1}]
}
```

`status` is `completed`, `code_error`, `runtime_error` or `limit_exceeded`. All four are returned with HTTP 200, because a mistake in the student's code is a result.

Compare confirmed logic with code. Send the `intended_algorithm` from `/api/v1/intent`, and `confirmed: true` once the student has agreed with it:

```json
{
  "problem_id": "largest-element",
  "intended_algorithm": {"...": "..."},
  "confirmed": true,
  "code": "int max = a[0]; ...",
  "input": {"a": [3, 5, 2, 9]}
}
```

`input` is optional. The report includes `verdict`, `findings` and `runs`, which holds all three traces on one input.

`/api/v1/replay` takes the same body, but `input` is required. It returns `runs` (the three traces), `frames` (for each moment, the step every version is at) and `splits` (where a version goes wrong on this input, and why). It answers 409 if the logic is unclear or the code cannot run.

`/api/v1/misconceptions` and `/api/v1/feedback` take the same body. The first also needs the `explanation`; the second needs `kind` (`conceptual` or `implementation`) and `language`, and returns the text and the audio as base64. Both use the server's own comparison, so they cannot be used to classify or speak any other text.

Failed requests have a readable `detail` and a stable `code`, such as `no_speech`, `unclear_speech`, `too_long` or `unsupported_format`. Limited requests return 429 or 503 with a `Retry-After` header.

Intent request:

```json
{
  "problem_id": "largest-element",
  "explanation": "I set max to 0, loop i from 1 while i < n, if a[i] is greater than max then max becomes a[i]. I print max."
}
```

Each step in the response has `evidence` (the student's words), `status` (`stated`, `implied` or `missing`) and `expression`. Here the mistaken `max = 0` is kept:

```json
"initialisation": {
  "evidence": "I set max to 0",
  "status": "stated",
  "expression": "max = 0"
}
```

`ambiguities` lists the questions to ask the student, and `needs_clarification` is true when there are any.
