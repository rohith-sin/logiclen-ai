# Testing

What is checked, how to run it, and what has not been checked. Results are from 25 December 2026 on Rohith's computer.

## Run it

```bash
cd backend
pytest                    # no network or API key needed
pytest -m live            # real Sarvam API, uses credits

cd frontend
npm test
npx tsc --noEmit -p .
npm run build
```

`tests/test_problems.py` is the slowest part. It can run beside the others in a second terminal.

## Suites

| Suite | What it checks | Result |
| --- | --- | --- |
| Backend | 622 tests: reading explanations, C interpreter, comparison, causes, playback, voice, speech, limits, damaged input | Passed. 6 skipped: they need GCC or a real Postgres |
| Frontend | 66 tests: whole journeys, playback, input, progress, XP, achievements, failures | Passed |
| Types and build | TypeScript and the production build | Passed |
| Live | 76 tests against the real Sarvam API | See below |
| GitHub Actions | Backend on Python 3.12, GCC comparison, Postgres counters, frontend | Has not run yet. It starts with the next push |

A skipped test is not a passed test. The GCC comparison is written, but has never run.

### How problems are tested

- Each verified solution is compared with a Python version on all of its test inputs.
- Correct code written in different ways must pass.
- For the four newer problems, 41 deliberate mistakes in code and 21 in the thinking must each give the right verdict and cause.
- Text the student sees before the report is checked for hints at the answer.
- The interpreter gave the same output as Clang on 1,441 runs of trusted programs. Student code is never compiled.

## Live API

| Tests | Last run | Result |
| --- | --- | --- |
| Reading explanations, largest element (16) | 25 Dec | Passed |
| Reading explanations, newer problems (13) | 25 Dec, after the latest change | Passed |
| Voice, five kinds of speech (6) | 25 Dec | Passed |
| Seven newer languages: typed, spoken, spoken feedback (21) | 25 Dec | Passed |
| From explanation to verdict (5) | Phase 7, not repeated since | Passed then |
| Prism, and feedback in four languages (15) | Phase 7, not repeated since | Passed then |

Model answers vary, so a live test can fail once and pass the next time. Two early failures were real and led to fixes: a deciding word translated into English, and a quote written in another script.

## Languages

| Column in the README | Meaning |
| --- | --- |
| Implemented | Can be chosen for speaking and for listening |
| Mock tested | Automatic tests cover its code, script and voice without the network |
| Live API tested | A typed explanation went through Sarvam 105B, and a mistake was translated by Mayura and spoken by Bulbul |
| Synthetic speech tested | Bulbul spoke an explanation, Saaras transcribed it and Sarvam 105B read it. The spoken feedback was transcribed again to check that code and numbers survived |
| Native speaker reviewed | A person who speaks the language judged it |

Synthetic speech is cleaner than real speech. No accuracy figure for real speakers is claimed. The only real speaker so far is Rohith, in Telugu: two recordings were heard correctly and one was rejected, cause unknown.

Telugu, Tamil, Hindi and English were tested with more explanations than the other seven, which have one of each kind.

## In the browser

Checked in Chromium with real requests:

- Try example on all five problems, with the report, likely reason and three runs
- An own explanation in Telugu and English, a mistake, the fix, and the change in the dashboard
- No overflow or cut text on any page at 1920x1080, 1440x900, 1366x768, 768x1024 and 375x812

Not checked: Safari, Firefox, a real phone, and screen readers.

## Failures

| Case | How it was tested |
| --- | --- |
| Server unreachable, or no answer in two minutes | Frontend tests |
| Sarvam unavailable, wrong key, no credits, rate limited | Backend tests with a stand-in for Sarvam |
| Daily budget used up | Backend tests, frontend tests, and Postgres with 600 competing requests |
| Silence, noise, damaged, too long or too large recordings | Backend tests |
| C that is invalid, damaged, endless or very large | Backend tests |
| Empty, vague or contradictory explanations | Backend and live tests |
| Repeated clicks, refreshing or leaving in the middle | Frontend tests |
| Browser storage damaged or blocked | Frontend tests |

Microphone errors have messages but no automatic test.

## Speed

Measured on the same computer while other tests were running, so these are rough.

| What | Time or size |
| --- | --- |
| Comparing one submission | 0.3 to 1.0 s for most programs, 2.5 s for the slowest |
| Code that never ends | Stopped and reported in about 3 s |
| Starting the API | About 3 s |
| Memory for one comparison | Under 1 MB of Python objects |
| Website, first load | 156 kB of JavaScript, compressed |
| Code editor, loaded when a problem opens | About 840 kB, compressed |

Speed on Vercel has not been measured.
