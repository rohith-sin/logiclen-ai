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

## Phase 3: Restricted C execution and tracing (not started)

- [ ] Choose the supported C subset for Largest Element
- [ ] Parse with pycparser and reject everything else with clear messages
- [ ] Interpret with limits on steps, memory and output
- [ ] Record a trace: line, variables, array state, comparisons
- [ ] Report out-of-bounds access and uninitialised variables

## Later

- [ ] Limit requests per visitor before the backend is public, to protect Sarvam credits
- [ ] Remove `/voice-test` when the workspace replaces it
