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
- An operator such as `>`, or the end of a loop, is kept only if the student's words support it.
- Clarification questions have fixed wording, so they cannot hint at the answer.

Every expression is also checked against a small C-like syntax. Malformed model output is retried.

## How voice input works

1. The browser records up to 28 seconds. The server accepts up to 30 seconds and 6 MB.
2. The server checks the recording and converts it to 16 kHz WAV in memory. Recordings are never saved.
3. Saaras transcribes it, keeping English terms such as "index" in English and the rest in its own script.
4. The student reads the transcript and fixes any misheard words.
5. Only the confirmed text goes to intent extraction.

Silence, noise and unclear speech are rejected with a message, so the student is never shown words they did not say.

To try it, start the server and open <http://127.0.0.1:8000/voice-test>.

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
| `POST` | `/api/v1/transcriptions` | Transcribe a recording for review |
| `POST` | `/api/v1/intent` | Convert a confirmed explanation into the intended algorithm |
| `GET` | `/api/v1/problems` | List the supported problems |
| `GET` | `/health` | Health check |

Send a recording as the raw request body, with its content type. `language` is optional (`te-IN`, `ta-IN`, `hi-IN` or `en-IN`) and adds a warning if another language is heard:

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/transcriptions?language=te-IN" \
  -H "Content-Type: audio/webm" --data-binary @recording.webm
```

Errors have a readable `detail` and a stable `code`, such as `no_speech`, `unclear_speech`, `too_long` or `unsupported_format`.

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

The live tests cover written English, romanised Telugu-English and Telugu script, and spoken Telugu, Telugu-English, Tamil-English, Hindi-English and English. Several explanations contain deliberate mistakes that must be kept.

The spoken tests use synthetic speech made with Bulbul. They show that the pipeline works, not how accurate it is for real students.

## Sarvam products used

| Product | Purpose | Code |
| --- | --- | --- |
| Sarvam 105B | Turns a multilingual explanation into structured intent | [`backend/app/intent.py`](backend/app/intent.py) |
| Saaras | Transcribes spoken explanations | [`backend/app/transcription.py`](backend/app/transcription.py) |

## Known limits

- Voice input has been tried by only one real speaker, in Telugu. Other speakers, accents and noisy rooms are untested.
- Spoken code such as "a of i" can be misheard, so the transcript should be checked.
- Recordings are limited to 30 seconds.
- Only algorithms with a single loop fit the current format.
- Model output can vary. When the service is unsure, it asks the student instead of guessing.
