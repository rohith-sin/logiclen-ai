# LogicLens AI

**Debug your thinking. Understand your code.**

[![Tests](https://github.com/rohith-sin/logiclen-ai/actions/workflows/tests.yml/badge.svg)](https://github.com/rohith-sin/logiclen-ai/actions/workflows/tests.yml)

A program is wrong. Is the bug in the student's *code*, or in their *idea*? LogicLens finds out. Students explain an algorithm aloud in their own language, write it in C, and see the exact step where the two part.

![A report: the thinking passed every input, the code gives the last match instead of the first](docs/images/report.jpg)

> **Status:** complete on a local computer. The public site and the demo video are not published yet.

## The problem

A compiler or an online judge says that a program is wrong. It cannot say why the student got it wrong. Two students with the same failing output may need opposite help:

- One has the wrong idea, and wrote it down faithfully.
- The other has the right idea, and slipped while typing it.

Many students in India also think about algorithms in Telugu, Tamil or Hindi, mixed with English terms, while most tools expect English.

## How LogicLens answers

It runs three versions of one solution on the same inputs, from 111 to 568 of them:

| Version | Where it comes from |
| --- | --- |
| **Expected logic** | A verified solution |
| **Your thinking** | The student's explanation, turned into steps and confirmed by the student |
| **Your code** | The student's C, run by a restricted interpreter |

Three rules make the answer trustworthy:

1. **No language model decides the verdict.** It comes from running all three versions.
2. **Mistakes are never corrected on the way in.** Every step keeps a quote of the student's words. If a step was not said, LogicLens asks.
3. **Every explanation comes from a recorded run**, with the simplest input that shows the mistake.

### A real example

A student explains linear search in Telugu and English:

> pos ni -1 ga pettukunta. Index 0 nunchi last element varaku chusta. a[i] target ki equal aithe pos lo i pettukoni **loop aapestha**. Chivariki pos print chesta.

They said that they stop after a match. Their code does not:

```c
int pos = -1;
for (int i = 0; i < n; i++)
if (a[i] == target) pos = i;
printf("%d", pos);
```

| Input `[1, 1]`, target 1 | Prints |
| --- | --- |
| Expected logic | 0 |
| Your thinking | 0 |
| Your code | **1** |

LogicLens answers: *the mistake is in your code. It gives the last match instead of the first.* The idea was right all along.

## Features

- Spoken or typed explanations in ten Indian languages and English, with a transcript the student corrects first
- Steps with the student's own words beside each one, and questions about anything missing
- A report with the cause, the line, the simplest failing input and how many inputs were affected
- Three synchronised runs that pause where they part
- A likely reason behind the mistake, always marked as a suggestion
- The explanation read aloud in the student's language
- Mistake memory, a dashboard, XP and achievements, from the student's own attempts, kept only in their browser

![The three runs side by side](docs/images/three-runs.jpg)

<details>
<summary>More screenshots</summary>

![The workspace, with the student's words beside each step](docs/images/workspace.jpg)

![Mistake memory](docs/images/mistake-memory.jpg)

</details>

**Ten problems**, with search, filters and progress for each concept:

| Concept | Problems |
| --- | --- |
| Largest and smallest | Largest Element, Smallest Element, Second-Largest Distinct Element |
| Totals and counting | Sum of an Array, Count Even Numbers, Count Occurrences |
| Searching | Linear Search, Last Occurrence, Binary Search |
| Sorting | Bubble Sort |

Smallest Element, Sum of an Array, Count Even Numbers, Count Occurrences and Last Occurrence are new. Their comparison is fully tested. Sarvam has read ten typed explanations of them correctly, but twice asked again about a step that was clear. Voice has not been tried on them. A new problem of a known kind needs only data: see [CONTRIBUTING.md](CONTRIBUTING.md).

## Sarvam AI at the core

| Product | What it does here | Code |
| --- | --- | --- |
| Saaras | Transcribes spoken explanations, including mixed speech | [`transcription.py`](backend/app/transcription.py) |
| Sarvam 105B | Turns an explanation into structured steps, with a quote for each | [`intent.py`](backend/app/intent.py) |
| Prism | Suggests the wrong idea behind a mistake, with a probability | [`misconceptions.py`](backend/app/misconceptions.py) |
| Mayura | Translates the explanation, with every number and expression checked | [`feedback.py`](backend/app/feedback.py) |
| Bulbul | Reads the explanation aloud | [`feedback.py`](backend/app/feedback.py) |

## How it works

```mermaid
flowchart LR
    A[Voice or text] -->|Saaras| B[Checked transcript]
    B -->|Sarvam 105B| C[Your thinking, confirmed]
    D[C code] --> E[Restricted interpreter]
    C --> E
    R[Expected logic] --> E
    E --> F[Verdict and counterexample]
    F --> G[Report and three runs]
    F -->|Prism| H[Likely reason]
    F -->|Mayura and Bulbul| I[Spoken explanation]
```

Student code is never compiled or run on the machine. A small interpreter runs it, with limits on steps and output. Recordings stay in memory and are never saved. [ARCHITECTURE.md](ARCHITECTURE.md) has the details and the API.

| Part | Built with |
| --- | --- |
| Backend | Python, FastAPI, Pydantic, pycparser, Sarvam SDK |
| Frontend | React, TypeScript, Vite, Tailwind CSS, Framer Motion, Monaco Editor |
| Usage limits | Supabase (Postgres) |
| Hosting | Vercel, prepared but not deployed. See [DEPLOYMENT.md](DEPLOYMENT.md) |

## Run it yourself

You need Python 3.10 or later, Node.js 22 or later and a [Sarvam API key](https://docs.sarvam.ai/api/getting-started/quickstart). Without a key, **Try example** still works: it uses saved logic in place of a new answer, says whether that came from Sarvam or was written by hand, and runs the comparison live.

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

Copy `.env.example` to `.env` and add your key to it. Git ignores `.env`. Then start the API:

```bash
cd backend
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

In a second terminal, start the website:

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173> and choose **Try example**. No account is needed. The API can be tried on its own at <http://127.0.0.1:8000/docs>.

A hosted server needs more settings, all listed in [DEPLOYMENT.md](DEPLOYMENT.md) and [`.env.example`](.env.example).

## Testing

```bash
cd backend && pytest                      # no network or API key needed
cd frontend && npm test && npm run build
```

- 1,038 backend tests and 83 frontend tests. Six of the backend tests need GCC or Postgres, and run on GitHub
- The interpreter gave the same result as GCC in 1,624 runs of trusted programs
- 174 deliberate mistakes in code and thinking must each get the right verdict and cause

`pytest -m live` calls the real Sarvam API and uses credits. [TESTING.md](TESTING.md) has the results, and what has not been tested.

### Languages

Telugu, Tamil, Hindi, Kannada, Malayalam, Marathi, Bengali, Gujarati, Punjabi, Odia and English.

| Check | Result |
| --- | --- |
| Automatic tests without the network | All eleven |
| Typed and spoken through the real Sarvam APIs, with synthetic speech from Bulbul | All eleven, on the first five problems |
| Real speech | Telugu only, one speaker |
| Wording reviewed by a native speaker | None yet |

Synthetic speech shows that the pipeline works, not how accurate it is for real people. The website itself is in English.

## Known limits

- C support covers `int`, one-dimensional arrays, `if`, `for`, `while` and `printf`. Pointers, `scanf`, `do`-`while`, `switch`, `?:`, other types and your own functions are refused with a message.
- Spoken code such as "a of i" can be misheard as "if i". LogicLens asks which one was said and changes nothing by itself.
- "Passed" means right on every tested input, not a mathematical proof.
- Only printed numbers are compared, so code that prints extra numbers is marked as different.
- Progress stays in one browser. There are no accounts.
- Model output can vary. When the service is unsure, it asks instead of guessing.

## Roadmap

1. Public site and a demo video
2. Checks by native speakers, and tests with real student voices
3. More C, and problems about plain numbers
4. Optional sign-in, to keep progress across devices

## Use of AI in building this project

LogicLens was built with an AI coding assistant, Claude Code by Anthropic. It wrote most of the code, tests and documentation, working from Rohith's instructions. Rohith chose the problem, the idea, the rules above, the scope and the design direction, gave feedback on the results as the project grew, and tested it with his own voice.

The assistant is not part of the product. The running application uses only the Sarvam products listed above.

## Developer

[Rohith Singothu](https://github.com/rohith-sin). Built for the Sarvam AI Year-End Hackathon 2026, Open Initiative track.
