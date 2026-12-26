# Tasks

## Phase 1: Sarvam 105B intent extraction (complete)

Pushed as `c28a9f8`.

## Phase 2: Saaras voice input (approved, real voice tests remaining)

- [x] Read the official Saaras documentation
- [x] Transcription endpoint for browser recordings (WebM, OGG, MP4, MP3, WAV)
- [x] Telugu, Telugu-English, Tamil, Hindi and English
- [x] Keep programming terms and the student's mistakes
- [x] Return the transcript for review, with editing before intent extraction
- [x] Handle silence, unclear speech, bad audio, wrong formats and API failures
- [x] Size and duration limits
- [x] Recordings kept in memory only
- [x] Automated tests, and real API tests with synthetic speech
- [x] Minimal recording page at `/voice-test`
- [x] Fix: a loop end the student never mentioned was being filled in
- [x] Rohith tests his own Telugu voice: 2 recordings transcribed, reported as heard correctly
- [x] 1 more recording in that test was rejected (422). The cause cannot be known, because nothing was kept. Refusals now log their reason, and a silent microphone is pointed out while recording
- [ ] Confirm the extracted logic for real speech, including a deliberate mistake
- [ ] Test real Tamil, Hindi and English speakers
- [ ] Test recording in Safari and Firefox (the rest of the site works in both engines)
- [x] Review and approval

## Phase 3: C execution and tracing (approved)

- [x] Parse with pycparser and report all unsupported code before running, with line numbers
- [x] Interpret `int` variables, arrays, conditions, loops and `printf`
- [x] Limits on steps, loop rounds, output, code size and input size
- [x] Report out-of-bounds access, unset variables, division by zero and overflow
- [x] Record a trace that plays forwards and backwards
- [x] `POST /api/v1/execute`
- [x] Test bubble sort, linear search, binary search and second largest against Python on random inputs
- [x] Fix: a stated comparison was sometimes dropped when Sarvam 105B contradicted itself
- [x] Review and approval

## Phase 4: Three-way comparison and counterexamples (approved)

- [x] Verified reference algorithm for Largest Element, kept away from the extraction prompt
- [x] Run the confirmed intended logic without correcting it
- [x] Verdict: correct, conceptual, implementation, both, explanation differs, unclear, or cannot run
- [x] Simplest counterexample for each mistake
- [x] First divergence, with the step and line in both traces
- [x] Point to the steps of the logic that need review
- [x] `POST /api/v1/compare`, with student confirmation required
- [x] Real Sarvam test from explanation to verdict
- [x] Review and approval

## Phase 5: Frontend foundation and coding workspace (approved)

- [x] React, TypeScript, Vite and Tailwind project with the design colours, fonts and logo
- [x] Home page with sidebar, for guests
- [x] Workspace: problem, voice with waveform, transcript review, logic steps, Monaco editor
- [x] Missing steps are asked about in place, and answers are read again
- [x] Report with verdict, counterexample and the point where two versions part
- [x] Try example runs the whole flow with real requests
- [x] Phone layout
- [x] Request limits and a daily Sarvam allowance
- [x] Remove `/voice-test`
- [x] Phase 5.1: causes explained from recorded runs, with general cause and counterexample
- [x] Phase 5.1: summaries give the number of inputs passed instead of "right" or "correct"
- [x] Phase 5.1: new landing page, problem cards, progress indicator and report layout
- [x] Phase 5.1: contrast, keyboard and overflow checked at 1920, 1440, 1366 and phone width
- [x] Review and approval of Phases 5 and 5.1

## Phase 6: Animated execution visualiser (approved)

- [x] `POST /api/v1/replay`: three real traces on one shared timeline
- [x] Three panels with array, pointer, variables, condition, code line, status and output
- [x] Play, pause, step, restart, timeline, four speeds, jump to the difference, full screen and keyboard
- [x] Pause at the point where a version goes wrong, with the cause and condition
- [x] Switch between the test input, the simplest failing input and a custom input
- [x] Phone layout with one panel at a time and shared controls
- [x] Try example plays the visualiser by itself
- [x] Reduced motion respected
- [x] Review and approval

## Phase 7: Spoken feedback and likely reasons (approved, listening checks remaining)

- [x] Prism picks the likely wrong idea from a fixed list, with its probability, and never decides the verdict
- [x] Unsure answers show two possible reasons, or none
- [x] Spoken explanation with Bulbul in Telugu, Tamil, Hindi and English, with the words on screen
- [x] Translation with Mayura, refused if an expression or number changes
- [x] Only the report's own text can be spoken or classified
- [x] Daily allowances for Prism, translation and speech
- [x] Real tests with all three products, and Saaras used to check the speech
- [ ] Rohith listens to the Telugu explanation
- [ ] Native speakers check Tamil and Hindi
- [x] Review and approval

## Phase 9: Deployment, testing, documentation and demo (in progress, before Phase 8)

### Preparation (waiting for review)

- [x] Daily budget in rupees, counted in Supabase, taken all or nothing. Tested on a real Postgres with 600 competing requests
- [x] A restart does not reset the budget. No database or no budget means no paid calls
- [x] Requests from other websites refused by the server, not only by CORS
- [x] Each comparison runs once for the report, the reason and the voice
- [x] 4 MB recording limit, tested at exactly 4 MB and one byte more
- [x] Try example works when the allowance is used up, and says so
- [x] Vercel configuration, security headers and microphone permission, tried in Chrome against the built site
- [x] All tests pass on Python 3.12
- [x] Benchmark script for the preview
- [x] README setup tested from a fresh clone, with and without an API key
- [x] Fix: `printf("-1")` was not counted as an answer, so right code could be judged wrong
- [x] GCC comparison passes on GitHub Actions: 1,624 runs

### Deployment

- [ ] Rohith creates the Supabase and Vercel accounts
- [ ] Set the daily budget
- [ ] Private preview, with every check in `DEPLOYMENT.md`
- [ ] Real voice from a phone, including the open voice items in Phase 2
- [ ] Public deployment, after approval

### Documentation and demo

- [x] README with problem statement, diagram, screenshots, languages and roadmap
- [ ] Live link and video in the README
- [x] `ARCHITECTURE.md` and `TESTING.md`
- [x] AI assistance disclosed in the README
- [ ] Demo recording

## Stage 1: configured problem engine and ten problems (built, waiting for review)

- [x] Results, prompts and schemas of the first five problems saved before the change, and unchanged after it
- [x] Family registry, and problems as data
- [x] Smallest Element, Sum of an Array, Count Even Numbers, Count Occurrences, Last Occurrence
- [x] Problem library by concept, with difficulty, status, progress, search and filters
- [x] A temporary problem added in a test with data only
- [x] `CONTRIBUTING.md`
- [ ] Review and approval
- [x] Live test of the five new problems with Sarvam: 10 explanations passed
- [ ] Two clear steps were asked about again: the condition in Count Even Numbers, and "continue until the end" in Last Occurrence
- [ ] Replace the five hand-written examples with real answers

## Stage 2: problems about plain numbers (designed, not started)

- [ ] Sum from 1 to N, Factorial, Sum of Digits, Reverse a Number. See `CONTRIBUTING.md`

## Phase 8: More problems, languages and memory (built, waiting for review)

- [x] Second-largest distinct element, linear search, binary search and bubble sort, each from explanation to playback
- [x] Seven more languages: Kannada, Malayalam, Marathi, Bengali, Gujarati, Punjabi and Odia
- [x] Mistake memory in the browser, without code, words or recordings
- [x] Dashboard, XP, levels, streak, six achievements and settings, from real attempts only
- [x] Recommendations from the latest mistakes
- [x] Unfinished work survives leaving a problem and playing the example
- [x] Fix: "minus one" said before the loop was lost, so right logic could be judged wrong
- [ ] Review and approval
- [ ] Native speakers check the new languages
- [ ] Optional sign-in (not planned before the deadline)
