# LogicLens AI

**Debug your thinking. Understand your code.**

LogicLens AI helps programming students find out *why* their code is wrong. It compares three versions of the same solution:

1. **Expected logic:** a verified reference algorithm.
2. **Intended logic:** what the student says they want to do, in their own language.
3. **Implemented logic:** what their C code actually does.

If the intention is wrong, the student has a conceptual mistake. If the intention is right but the code differs, it is an implementation mistake. The two need different help.

Built by [Rohith Singothu](https://github.com/rohith-sin) for the Sarvam AI Year-End Hackathon, Open Initiative track.

## Status

| Part | State |
| --- | --- |
| Intended logic from a written explanation (Sarvam 105B) | Working |
| Voice explanations in Telugu, Tamil, Hindi and English (Saaras) | Working, tested with synthetic speech and one Telugu speaker |
| Running and tracing the student's C code | Working for a small subset of C |
| Three-way comparison and counterexamples | Working for largest element |
| Coding workspace with voice, editor and report | Working for largest element |
| Animated side-by-side execution | Working for largest element |
| Likely reason behind a mistake (Prism) | Working for largest element |
| Spoken feedback in Telugu, Tamil, Hindi and English (Translate, Bulbul) | Working, checked with speech recognition, not yet by native speakers |

The first supported problem is *Largest Element in an Array*.

## How intent extraction works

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

## How voice input works

1. The browser records up to 28 seconds. The server accepts up to 30 seconds and 4 MB.
2. The server checks the recording and converts it to 16 kHz WAV in memory. Recordings are never saved.
3. Saaras transcribes it, keeping English terms such as "index" in English and the rest in its own script.
4. The student reads the transcript and fixes any misheard words.
5. Only the confirmed text goes to intent extraction.

Silence, noise and unclear speech are rejected with a message, so the student is never shown words they did not say.

To try it, choose Speak in the workspace.

## How C code is run

Student code is never compiled or run on the machine. It is parsed with pycparser and run by a small interpreter that supports only the C needed for these problems:

- `int` variables and one-dimensional `int` arrays
- arithmetic, comparison and logical operators, `++`, `--` and assignments such as `+=`
- `if`, `else`, `for`, `while`, `break`, `continue` and `return`
- `printf` with `%d` and `%i`

Anything else is reported with its line number before the code runs. Mistakes are never fixed: a loop that stops too early stops too early.

The interpreter reports errors that real C often hides: reading outside an array, using a variable before it has a value, dividing by zero, and `int` overflow. It stops a program after 5,000 steps, 1,000 rounds of one loop or 2,000 characters of output.

Every step is recorded with the line, the variables and arrays after it, what changed, the array elements used, the result of each condition and the loop round. Each step is a complete snapshot, so playback can go forwards, backwards or straight to any step.

## How the comparison works

The three versions are run by the same interpreter on the same inputs, over 550 for the first problem. The verdict depends on what they do, not on how they look, so a different but correct solution counts as correct.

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

## Watching all three run

The report plays the three runs side by side: the expected logic, the student's thinking and their code. Each panel shows the array, the loop index, the answer so far, the last condition with its numbers, the current line and the output.

- Everything on screen comes from the recorded traces. Nothing is animated from a script.
- The runs are lined up by what they do, not by step number. When all three read the array from left to right they are matched by element, otherwise by loop round. A version with nothing to do waits, and one that has finished stays visible.
- Playback pauses where a version first goes wrong, marks the condition behind it and says why. Coral marks a mistake in the code and amber a mistake in the thinking, always with a text label.
- A version that takes another route to the same answer is not marked as a mistake.
- The runs can be replayed on the student's test input, on the simplest failing input, or on any input they type.

Keys, while the player has focus: Space plays or pauses, the left and right arrows move one step, Home restarts, D jumps to the difference and F opens full screen. The system setting for reduced motion is respected.

## Why it happened, and hearing it explained

The comparison shows what went wrong. Two more steps help the student understand it. Neither can change the verdict.

**A likely reason.** Sarvam Prism reads the student's explanation, confirmed logic and code, and picks from ten common wrong ideas, such as counting positions from 1. It returns a calibrated probability for each:

| Prism's best answer | What the student sees |
| --- | --- |
| 75% or more | One reason, marked as a suggestion |
| 40% to 75% | Up to two possible reasons |
| Under 40% | Nothing |

Each reason ends with a question that leads the student back to the mistake without giving the fix. One of the ten is "perhaps only a slip", because not every mistake comes from a wrong idea.

**A spoken explanation.** The words come from the report, not from a language model. Mayura translates them and Bulbul speaks them, with the text on screen. Conditions such as `i < n - 1` stay as code during translation, and the server checks that every expression and number came back unchanged. If not, it tries once more, and then refuses to speak it. The speech is synthetic.

The same clip is made only once while the server runs, and kept in memory.

## Setup

You need Python 3.10 or later and a [Sarvam API key](https://docs.sarvam.ai/api/getting-started/quickstart).

```bash
git clone https://github.com/rohith-sin/logiclen-ai.git
cd logiclen-ai
python -m venv .venv
```

Activate the environment:

```bash
source .venv/bin/activate       # macOS or Linux
.venv\Scripts\Activate.ps1      # Windows PowerShell
```

You also need Node.js 22 or later for the workspace.

Install the packages, then copy `.env.example` to `.env` and add your key to it. Git ignores `.env`.

```bash
cd backend
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

In a second terminal, start the workspace:

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173> and choose **Try example** to see the whole flow. No account is needed. The API can be tried on its own at <http://127.0.0.1:8000/docs>.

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

When the budget is used up, **Try example** still runs. It uses an earlier real answer from Sarvam 105B in place of a new one, says so, and compares live.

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

Send a recording as the raw request body, with its content type. `language` is optional (`te-IN`, `ta-IN`, `hi-IN` or `en-IN`) and adds a warning if another language is heard:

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

Each of the six steps in the response has `evidence` (the student's words), `status` (`stated`, `implied` or `missing`) and `expression`. Here the mistaken `max = 0` is kept:

```json
"initialisation": {
  "evidence": "I set max to 0",
  "status": "stated",
  "expression": "max = 0"
}
```

`ambiguities` lists the questions to ask the student, and `needs_clarification` is true when there are any.

## Tests

Run these from `backend`:

```bash
pytest            # fast, no network or API key needed
pytest -m live    # calls the real Sarvam API and uses a few credits
```

Run `npm test` from `frontend` to test the workspace.

GitHub Actions runs the tests on Python 3.12 for every push, without an API key. It also compares the interpreter with GCC on trusted programs, and runs the usage counters on a real Postgres. Student code is never compiled.

The live tests cover written English, romanised Telugu-English and Telugu script, and spoken Telugu, Telugu-English, Tamil-English, Hindi-English and English. Several explanations contain deliberate mistakes that must be kept.

The spoken tests use synthetic speech made with Bulbul. They show that the pipeline works, not how accurate it is for real students.

## Sarvam products used

| Product | Purpose | Code |
| --- | --- | --- |
| Sarvam 105B | Turns a multilingual explanation into structured intent | [`backend/app/intent.py`](backend/app/intent.py) |
| Saaras | Transcribes spoken explanations | [`backend/app/transcription.py`](backend/app/transcription.py) |
| Prism | Suggests the wrong idea behind a mistake | [`backend/app/misconceptions.py`](backend/app/misconceptions.py) |
| Mayura (Translate) | Puts the explanation into the student's language | [`backend/app/feedback.py`](backend/app/feedback.py) |
| Bulbul | Speaks the explanation | [`backend/app/feedback.py`](backend/app/feedback.py) |

## Known limits

- Voice input has been tried by only one real speaker, in Telugu. Other speakers, accents and noisy rooms are untested.
- Spoken code such as "a of i" can be misheard, so the transcript should be checked.
- Translations keep every number and expression, but the wording around them has not been checked by native speakers. The English report is always shown.
- Recordings are limited to 30 seconds.
- Only algorithms with a single loop fit the current format for intended logic.
- C support is limited to the list above. Pointers, `scanf`, `do`-`while`, `switch`, `?:`, other types and your own functions are not supported.
- The comparison supports one problem so far. "Correct" means right on every input tried, not a mathematical proof.
- Only printed numbers are compared, so code that also prints other numbers, such as the array size, is marked as different.
- The interpreter has been checked against Python versions of the algorithms. On 1,441 runs of trusted programs it gave the same results as Clang on a developer computer. A stricter comparison with GCC, which also checks array bounds, runs on GitHub Actions and has not run yet.
- Model output can vary. When the service is unsure, it asks the student instead of guessing.
