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
- [ ] Find out why 1 more recording in that test was rejected (422)
- [ ] Confirm the extracted logic for real speech, including a deliberate mistake
- [ ] Test real Tamil, Hindi and English speakers
- [ ] Test recording in Safari and Firefox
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
- [ ] Check the interpreter against a real C compiler
- [x] Review and approval

## Phase 4: Three-way comparison and counterexamples (not started)

- [ ] Verified reference algorithm for Largest Element, kept away from the extraction prompt
- [ ] Turn the confirmed intended logic into steps that can run
- [ ] Compare the three traces and find the first divergence
- [ ] Find a small counterexample input
- [ ] Classify: conceptual, implementation, both, or unclear explanation

## Later

- [ ] Limit requests per visitor before the backend is public, to protect Sarvam credits
- [ ] Remove `/voice-test` when the workspace replaces it
