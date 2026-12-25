# LogicLens AI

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
| Voice explanations in Indian languages | Planned |
| Running and tracing the student's C code | Planned |
| Three-way comparison, counterexamples and visualisation | Planned |
| Spoken feedback in the student's language | Planned |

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
- An operator such as `>` is kept only if the student's words support it.
- Clarification questions have fixed wording, so they cannot hint at the answer.

Every expression is also checked against a small C-like syntax. Malformed model output is retried.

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

Install the packages, then copy `.env.example` to `.env` and add your key to it. Git ignores `.env`.

```bash
cd backend
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/docs> to try the API in a browser.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/v1/intent` | Convert an explanation into the intended algorithm |
| `GET` | `/api/v1/problems` | List the supported problems |
| `GET` | `/health` | Health check |

Request:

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

The live tests cover English, romanised Telugu-English and Telugu script, including explanations with deliberate mistakes.

## Sarvam products used

| Product | Purpose | Code |
| --- | --- | --- |
| Sarvam 105B | Turns a multilingual explanation into structured intent | [`backend/app/intent.py`](backend/app/intent.py) |

## Known limits

- Explanations are typed for now. Voice input is the next step.
- Only algorithms with a single loop fit the current format.
- Model output can vary. When the service is unsure, it asks the student instead of guessing.
