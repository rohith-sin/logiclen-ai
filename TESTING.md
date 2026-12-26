# Testing

What is checked, how to run it, and what has not been checked. Results are from 25 and 26 December 2026 on Rohith's computer.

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
| Backend | 1,032 tests: reading explanations, C interpreter, comparison, causes, playback, voice, speech, limits, damaged input, adding a problem | Passed. 6 more are skipped here, because they need GCC or a real Postgres. GitHub Actions runs them |
| Frontend | 83 tests: whole journeys, problem library, misheard expressions, playback, input, progress, XP, achievements, failures | Passed |
| Types and build | TypeScript and the production build | Passed |
| Live | 86 tests against the real Sarvam API | See below |
| GitHub Actions | Backend on Python 3.12, GCC comparison, Postgres counters, frontend | Passed for `d2a1984` on `feat/problem-engine`: 1,038 backend and 83 frontend tests, with nothing skipped |

A skipped test is not a passed test.

The GCC comparison runs 232 trusted programs on 7 inputs each: 1,624 runs with the same output and the same kind of error. Its first two runs failed because of the test program itself: memory that was not freed, and `if (v + v)`, which GCC shortens before it checks for overflow. The interpreter was not changed.

### How problems are tested

- Each verified solution is compared with a Python version on all of its test inputs.
- Correct code written in different ways must pass.
- For the nine problems after the first, 127 deliberate mistakes in code and 47 in the thinking must each give the right verdict and cause. The five newest have 85 and 25 of these. Their explanations were also read one by one.
- For the first five problems, 115 saved reports and playbacks from before the engine was generalised must stay the same, byte for byte. So must the prompts, schemas and ideas sent to Sarvam.
- A temporary problem is added with data only, and a temporary family without an array.
- Text the student sees before the report is checked for hints at the answer.
- The interpreter gave the same output as Clang on 1,441 runs of trusted programs. Student code is never compiled.

## The five newest problems

Smallest Element, Sum of an Array, Count Even Numbers, Count Occurrences and Last Occurrence.

| Part | How it was tested |
| --- | --- |
| Comparison, causes, playback | Really run, with no stand-in |
| Reading explanations | Typed, two for each problem, by the real Sarvam 105B. See below |
| Likely reasons and spoken feedback, in all eleven languages | Stand-ins for Prism, Mayura and Bulbul only |
| Transcription | Nothing in it depends on the problem. No recording about these problems was tried |
| Try example | The explanation is ours and its logic is written by hand, which the screen says when it is used |

## Live API

| Tests | Last run | Result |
| --- | --- | --- |
| Reading explanations, largest element (16) | 25 Dec | Passed |
| Reading explanations, newer problems (13) | 25 Dec, after the latest change | Passed |
| Reading explanations, the five newest problems (10) | 26 Dec | Passed, but two clear steps were asked about again |
| Voice (6), and seven newer languages spoken (7) | 25 Dec, after the key terms changed | Passed |
| Seven newer languages: typed, spoken, spoken feedback (21) | 25 Dec | Passed |
| From explanation to verdict (5) | 25 Dec | Passed |
| Prism (7) | 25 Dec | Passed |
| Spoken feedback in four languages, heard again (8) | Phase 7, not repeated since | Passed then |

For the five newest problems, no step was recorded wrongly and every deliberate mistake was kept. A live test still passes when up to two steps come back as questions, and that hid two weak answers:

- Count Even Numbers: the student said "If a[i] % 2 is equal to 0", and was asked for the condition again.
- Last Occurrence: the student said "continue until the end", and was asked what happens after a match. This one also took three requests.

The cause is not known yet, because only the final answers were kept. These students must answer one more question before they get a report.

Model answers vary, so a live test can fail once and pass the next time. Two early failures were real and led to fixes: a deciding word translated into English, and a quote written in another script.

## Languages

| Column in the README | Meaning |
| --- | --- |
| Implemented | Can be chosen for speaking and for listening |
| Mock tested | Automatic tests cover its code, script and voice without the network |
| Live API tested | A typed explanation went through Sarvam 105B, and a mistake was translated by Mayura and spoken by Bulbul |
| Synthetic speech tested | Bulbul spoke an explanation, Saaras transcribed it and Sarvam 105B read it. The spoken feedback was transcribed again to check that code and numbers survived |
| Native speaker reviewed | A person who speaks the language judged it |

Synthetic speech is cleaner than real speech. No accuracy figure for real speakers is claimed. The only real speaker so far is Rohith, in Telugu: two recordings were heard correctly and one was rejected. The recording and the reason were not kept, so the cause cannot be known. The server now logs the reason, size and length of a refused recording, and nothing that was said.

Telugu, Tamil, Hindi and English were tested with more explanations than the other seven, which have one of each kind.

## In the browser

Checked in Chromium with real requests:

- Try example on the first five problems, with the report, likely reason and three runs
- An own explanation in Telugu and English, a mistake, the fix, and the change in the dashboard
- No overflow or cut text on any page at 1920x1080, 1440x900, 1366x768, 768x1024 and 375x812

Checked with automatic browsers, on the real interface and comparison, with saved answers in place of Sarvam:

| Browser | Checked |
| --- | --- |
| Firefox 1366x768 | Every page, and all five problems from example to report |
| WebKit, the engine of Safari, as an iPhone 13 | The same |
| Chromium as a Pixel 7, and at 320 px wide | Home, workspace, two reports |

Checked again after the problem library was built, with saved or hand-written logic in place of Sarvam:

| Browser | Checked |
| --- | --- |
| Chromium and Firefox 1366x768, WebKit as an iPhone 13 | The five newest problems from example to report. The library empty, in use, filtered and without a match |
| Chromium and Firefox at 320, 768 and 1024 px wide | The library |
| Firefox, and Chromium as a Pixel 7 | Largest Element and Bubble Sort from example to report |

No page errors, no overflow, and no WCAG A or AA problem found by axe. The whole example can be reached and played with the keyboard alone. An automatic check finds only some accessibility problems.

In Chromium, a silent microphone and a synthetic Telugu recording went through the real recorder, the server and Saaras.

Not checked: real Safari, a real phone, recording in Firefox or Safari, and screen readers.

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

Microphone errors have messages but no automatic test. A microphone that gives no sound is pointed out after 3 seconds of recording.

## Speed

Measured on the same computer while other tests were running, so these are rough.

| What | Time or size |
| --- | --- |
| Comparing one submission | 0.3 to 1.0 s for most programs, 2.5 s for the slowest |
| Code that never ends | Stopped and reported in about 3 s |
| Starting the API | About 3 s |
| Memory for one comparison | Under 1 MB of Python objects |
| Website, first load | 159 kB of JavaScript, compressed |
| Code editor, loaded when a problem opens | About 840 kB, compressed |

Speed on Vercel has not been measured.
