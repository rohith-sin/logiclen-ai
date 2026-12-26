# LogicLens AI: project context

Read this first, then `TASKS.md` for current work and `private/` for planning notes. That folder is ignored by Git: never commit it or copy budgets, targets or drafts from it into public files.

- **Tagline:** Debug your thinking. Understand your code.
- **Developer:** Rohith Singothu (`rohith-sin`), solo
- **Event:** Sarvam AI Year-End Hackathon 2026, Open Initiative track. Closes at 12 AM IST on 30 December 2026.
- **Priority:** a working, polished product.

## Core idea

Compare three versions of one solution:

1. **Expected logic:** a verified reference algorithm.
2. **Intended logic:** the student's spoken explanation, structured and confirmed by the student.
3. **Implemented logic:** what the student's C code does when it runs.

From these, identify conceptual mistakes, implementation mistakes, both together, and ambiguous explanations.

## Rules that must not be broken

- **Never silently correct or complete the student's logic**, in transcription, extraction or display. If something was not said, it is missing and the student is asked.
- The extraction model never sees the reference algorithm.
- Text shown to students before the report must not hint at the answer.
- Speech key terms must not include comparison words such as "greater".
- A transcript goes to intent extraction only after the student confirms it.
- Recordings stay in memory. Never write them to disk, a database or logs.
- The comparison engine is deterministic. Language models explain results; they do not decide them.
- Student C code runs only in our restricted interpreter. Never compile it or run it natively.
- Every Sarvam integration needs a real purpose. Never invent test results; label synthetic speech as synthetic.

## Architecture

| Layer | Choice | State |
| --- | --- | --- |
| Backend | Python, FastAPI, Pydantic | In use |
| C execution | pycparser and a restricted interpreter with tracing | In use |
| Comparison | Deterministic engine with counterexamples | In use |
| Frontend | React, TypeScript, Vite, Tailwind CSS, Framer Motion, Lucide React, Monaco Editor, custom SVG animation | In use |
| Data | Guest progress in the browser. Supabase only for usage counts | In use |
| Hosting | One Vercel project for the website and the API, Supabase for usage counts, Render as fallback. See `DEPLOYMENT.md` | Prepared, not deployed |

Inside `execution/`, code flows one way: `source.py` (comments, headers) → `checker.py` (parse, reject unsupported code before running) → `interpreter.py` (run and record) → `trace.py` (the format). `expressions.py` holds shared operator rules, and `engine.py` is the entry point: `execute(code, inputs)`.

- Trace steps are full snapshots. Rebuild state from them, not from `changes`.
- To support more C, add it to the checker and the interpreter together, with tests.
- Prism only suggests a reason. It never changes a verdict or a cause, and it is always labelled as a suggestion with its probability.
- Spoken text is built from the report. Code stays between backticks until it is spoken, and `keeps_facts` must pass before a translation is used. Never speak or classify text sent by a client.
- Questions in `IDEAS` must not give the fix.
- Paid calls fail closed: with no database, no budget or no answer from the database, a hosted server refuses them. Never rely on CORS for protection.
- `compare_once` in `main.py` shares one report between the routes. Never change the returned report.
- `tests/c_programs.py` holds trusted programs only. Never compile student code, in tests or anywhere else.
- To add a problem, follow `CONTRIBUTING.md`. A problem of a known family is data only. Never compare a problem id or a family name in engine code: add a property to `families.py`, or an entry to `comparison/families.py`.
- `tests/baseline.json` holds the results, prompts and schemas of the first five problems. Renew it only for an intended change. The live tests were run on exactly those prompts.
- `writtenByHand` in `examples.json` marks logic that Sarvam never read. Remove it only after a real answer replaces the logic.

Inside `comparison/`: `logic.py` writes the six intent steps as C, `inputs.py` lists test inputs simplest first, `engine.py` decides the verdict from behaviour, `divergence.py` matches traces by array element, `explain.py` states the cause, and `timeline.py` lines up the traces for playback.

- Only `comparison/` may import `reference.py`. A test checks that the extraction prompt never contains the answer.
- Every explanation must come from a trace or from counts over the tested inputs. State a general cause only if runs on several array lengths confirm it, and never say "correct" or "right" for something that was only tested. Add a case to `test_explain.py` for each new kind of cause.
- Return no findings, traces or reference while the student's logic is unclear or their code cannot run.
- `replay()` marks a split only if a result is wrong. A different path to the same answer is never a mistake. A split is shown only once the blamed code has run.
- A problem's `shape` names its family (scan, collect, find, two_best, halving, sort), which chooses how its steps become C, how traces are matched and which class explains them. `known_results.py` names typical wrong results of single problems.
- Every explanation has an `area` (loop, start, comparison, update, output, other). Mistake memory counts it.

Backend modules in `backend/app`:

| File | Purpose |
| --- | --- |
| `main.py` | Routes and dependencies |
| `audio.py` | Checks recordings and converts them to 16 kHz WAV, in memory |
| `transcription.py` | Saaras speech to text |
| `intent.py` | Sarvam 105B intent extraction, with checks against the student's words |
| `intent_steps.py` | Steps, prompt rules and checks for every shape except the first problem's |
| `languages.py` | The eleven languages, their Bulbul voices and scripts. Add a language here and in `content.ts` |
| `problems/` | Problem catalogue: data only, one file for each concept. No reference answers here |
| `families.py` | The kinds of algorithm and their properties |
| `execution/` | Checks and interprets student C code and records the trace. No Sarvam imports |
| `comparison/` | Runs all three versions, decides the verdict, finds counterexamples. Holds the reference solutions |
| `misconceptions.py` | The list of wrong ideas, and Prism classification |
| `feedback.py` | Spoken script from the report, Mayura translation with fact checks, Bulbul speech |
| `errors.py` | Maps upstream failures to safe messages |
| `limits.py` | Request limits and the daily budget in rupees. Every paid call must go through `limits.spend` before it is made |
| `usage.py` | Where counts are kept: Supabase, or memory on a developer's computer. The SQL is in `supabase/usage.sql` |

In `frontend/src`: `App.tsx` (hash routes), `Home.tsx` (sidebar shell), `pages/` (problem library, dashboard, mistake memory, achievements, settings), `Workspace.tsx` (all workspace state and the example), `progress.ts` (attempts and everything worked out from them), `api.ts` (all requests), and `components/`.

- Any edit to the explanation or code clears the logic, confirmation or report that depended on it.
- Answers to our questions are added to the explanation as the student's words only. Never add the question text.
- "Try example" makes real requests. Only if Sarvam cannot answer does it use `fixtures/examples.json`, earlier real answers or logic marked `writtenByHand`, and then the screen must say so. The comparison is always live. A student's own explanation never gets a saved answer.
- Progress is a list of attempts in `localStorage`. XP, streaks, achievements and advice are computed from it, never stored. Never keep code, explanations or recordings, and never count the example.
- `drafts.ts` keeps unfinished work in memory only.
- `playback.ts` turns a replay into what each panel shows. The frame number is the only playback state, so every moment looks the same however it was reached. Never invent steps in the interface.
- `fixtures/replays.json` holds real replays for the interface tests. If `test_replay.py` says it is out of date, delete it and run that test again.
- Colour tokens are in `index.css`. Do not use other colours.

## Sarvam integrations

1. Sarvam 105B: intent extraction (done)
2. Saaras: voice input (done)
3. Bulbul: spoken debugging feedback (done)
4. Prism: misconception classification (done)
5. Translate: multilingual explanations (done for spoken feedback)
6. Document AI: read programming questions from documents
7. Token Factory embeddings: find similar past mistakes

Before changing Sarvam code, read <https://docs.sarvam.ai/api/developer-tools/build-with-ai.md> and the endpoint's own page. Check models, prices and languages there, not from memory.

## Product scope

- **Problems:** largest, smallest and second-largest element, sum of an array, count even numbers, count occurrences, linear search, last occurrence, binary search, bubble sort. The five newest passed ten typed live tests. Voice, Prism and speech have not been tried live on them.
- **Screens:** landing, sign-in and onboarding, dashboard, problem library, fullscreen coding workspace, three-way visualiser, AI debug report, mistake memory, achievements and profile.
- **Signature feature:** three synchronised execution panels with array animation, variables, active indexes, highlighted code lines, a timeline, playback controls and divergence detection.

## Design

Deep charcoal theme, Inter and JetBrains Mono. A dashboard with a sidebar, and an immersive fullscreen workspace.

| Colour | Meaning |
| --- | --- |
| Violet | Main accent and primary buttons; "Your thinking" panel |
| Cyan | Second accent; "Your code" panel |
| Emerald | Correct logic; "Expected logic" panel |
| Coral | Errors |
| Amber | Warnings and steps that need an answer |

## Roadmap

1. Sarvam 105B intent extraction
2. Saaras voice input
3. Restricted C execution and tracing
4. Three-way comparison and counterexamples
5. Frontend foundation and coding workspace
6. Animated execution visualiser
7. Bulbul feedback and Prism classification
8. More problems and languages, mistake memory, gamification
9. Deployment, testing, documentation and demo

Phase 8 is built, without sign-in. Phase 9 is waiting for accounts and approval to deploy. `ARCHITECTURE.md`, `TESTING.md` and `DEPLOYMENT.md` must stay true when the code changes.

Work on one phase at a time and stop for Rohith's review after each.

## Working rules

- Run `pytest` in `backend`, and `npm test` and `npm run build` in `frontend`, before every commit. Run `pytest -m live` after changing prompts or Sarvam calls. Keep live runs under 60 chat requests a minute.
- Ask Rohith before every commit, push, public post or form.
- Commits are authored and committed by Rohith Singothu only, without co-author trailers. AI assistance is disclosed in the README and must stay there. Check both before pushing.
- Never commit credentials or recordings. The API key lives in `.env`.
- Never backdate or manufacture commits.
- After each phase, report features, files, tests, real API results, issues and a suggested commit in the chat. Credit use and planning go in `private/`.
