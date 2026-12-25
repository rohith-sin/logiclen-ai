# LogicLens AI

**Debug your thinking. Understand your code.**

LogicLens shows programming students whether a bug comes from their *idea* or from their *code*. Students explain an algorithm aloud in their own language, write it in C, and see the exact step where the two part.

![A report: the thinking passed every input, the code gives the last match instead of the first](docs/images/report.jpg)

| Live site | Demo video |
| --- | --- |
| Not published yet | Not published yet |

Built by [Rohith Singothu](https://github.com/rohith-sin) for the Sarvam AI Year-End Hackathon 2026, Open Initiative track.

## The problem

A compiler or an online judge says that a program is wrong. It cannot say why the student got it wrong. Two students with the same failing output may need opposite help:

- One has the wrong idea, and wrote it down faithfully.
- The other has the right idea, and slipped while typing it.

Many students in India also think about algorithms in Telugu, Tamil or Hindi, mixed with English terms, while every tool expects English.

## The idea

LogicLens compares three versions of one solution on the same inputs:

| Version | Where it comes from |
| --- | --- |
| **Expected logic** | A verified solution |
| **Your thinking** | The student's explanation, turned into steps and confirmed by the student |
| **Your code** | The student's C, run by a restricted interpreter |

The student's mistakes are never corrected on the way in. If a step was not said, LogicLens asks.

### An example

> pos ni -1 ga pettukunta. Index 0 nunchi last element varaku chusta. a[i] target ki equal aithe pos lo i pettukoni **loop aapestha**. Chivariki pos print chesta.

The student said they stop after a match. Their code does not:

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

LogicLens answers: *the mistake is in your code. It gives the last match instead of the first*, on exactly those inputs where the target appears more than once.

## What it does

- Spoken or typed explanations in eleven languages, with a transcript the student corrects first
- Steps with the student's own words beside each one, and questions about anything missing
- A report with the cause, the line, the simplest failing input and how many inputs were affected
- Three synchronised runs that pause where they part
- A likely reason behind the mistake, always marked as a suggestion
- The explanation read aloud in the student's language
- Mistake memory, a dashboard, XP and achievements, from real attempts only

![The three runs side by side](docs/images/three-runs.jpg)

![The workspace, with the student's words beside each step](docs/images/workspace.jpg)

![Mistake memory](docs/images/mistake-memory.jpg)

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

The verdict comes from running all three versions, not from a language model. Student code is never compiled or run on the machine. [ARCHITECTURE.md](ARCHITECTURE.md) has the details and the API.

## Sarvam products used

| Product | Purpose | Code |
| --- | --- | --- |
| Saaras | Transcribes spoken explanations, including mixed speech | [`transcription.py`](backend/app/transcription.py) |
| Sarvam 105B | Turns an explanation into structured steps, with a quote for each | [`intent.py`](backend/app/intent.py) |
| Prism | Suggests the wrong idea behind a mistake, with a probability | [`misconceptions.py`](backend/app/misconceptions.py) |
| Mayura (Translate) | Puts the explanation into the student's language | [`feedback.py`](backend/app/feedback.py) |
| Bulbul | Reads the explanation aloud | [`feedback.py`](backend/app/feedback.py) |

## Problems

Largest Element, Linear Search, Second-Largest Distinct Element, Binary Search and Bubble Sort. Each has a verified solution, its own steps, test inputs, explanations and an example.

## Languages

| Language | Implemented | Mock tested | Live API tested | Synthetic speech tested | Native speaker reviewed |
| --- | --- | --- | --- | --- | --- |
| Telugu | Yes | Yes | Yes | Yes | Recordings by one speaker; wording not reviewed |
| Tamil | Yes | Yes | Yes | Yes | No |
| Hindi | Yes | Yes | Yes | Yes | No |
| Kannada | Yes | Yes | Yes | Yes | No |
| Malayalam | Yes | Yes | Yes | Yes | No |
| Marathi | Yes | Yes | Yes | Yes | No |
| Bengali | Yes | Yes | Yes | Yes | No |
| Gujarati | Yes | Yes | Yes | Yes | No |
| Punjabi | Yes | Yes | Yes | Yes | No |
| Odia | Yes | Yes | Yes | Yes | No |
| English | Yes | Yes | Yes | Yes | No |

Synthetic speech was made with Bulbul. It shows that the pipeline works, not how accurate it is for real people. The website itself is in English. [TESTING.md](TESTING.md) says what each column means.

## Technology

| Part | Used |
| --- | --- |
| Backend | Python, FastAPI, Pydantic, pycparser, Sarvam SDK |
| Frontend | React, TypeScript, Vite, Tailwind CSS, Framer Motion, Monaco Editor |
| Usage limits | Supabase (Postgres) |
| Hosting | Vercel, prepared but not deployed. See [DEPLOYMENT.md](DEPLOYMENT.md) |

## Setup

You need Python 3.10 or later, Node.js 22 or later and a [Sarvam API key](https://docs.sarvam.ai/api/getting-started/quickstart).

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

### Environment variables

| Name | Needed | Purpose |
| --- | --- | --- |
| `SARVAM_API_KEY` | Yes | Your Sarvam key. It stays on the server |
| `DAILY_BUDGET_RUPEES` | On a hosted server | The most to spend in a day |
| `SUPABASE_URL`, `SUPABASE_SECRET_KEY` | On a hosted server | Where usage is counted |
| `CRON_SECRET`, `TRUSTED_PROXIES`, `ALLOWED_ORIGINS` | On a hosted server | See [DEPLOYMENT.md](DEPLOYMENT.md) |

[`.env.example`](.env.example) lists the rest.

## Tests

```bash
cd backend && pytest                      # no network or API key needed
cd frontend && npm test && npm run build
```

`pytest -m live` calls the real Sarvam API and uses credits. [TESTING.md](TESTING.md) describes the suites and the latest results.

## Known limits

- Real speech has been tried by only one person, in Telugu. Other speakers, accents and noisy rooms are untested.
- Spoken code such as "a of i" can be misheard as "if i". LogicLens asks which one was said and changes nothing by itself.
- Translations keep every number and expression, but native speakers have not checked the wording. The English report is always shown.
- C support covers `int`, one-dimensional arrays, `if`, `for`, `while` and `printf`. Pointers, `scanf`, `do`-`while`, `switch`, `?:`, other types and your own functions are not supported.
- "Passed" means right on every tested input, not a mathematical proof.
- Only printed numbers are compared, so code that prints extra numbers is marked as different.
- Progress stays in one browser. There are no accounts.
- Model output can vary. When the service is unsure, it asks instead of guessing.

## Roadmap

1. Public deployment and a demo video
2. Checks by native speakers, and tests with real student voices
3. More problems, including nested loops over grids and strings
4. Optional sign-in, to keep progress across devices
5. Reading problems from documents, and finding similar past mistakes

## Developer

Rohith Singothu, [@rohith-sin](https://github.com/rohith-sin). [DEMO.md](DEMO.md) has a guided tour.
