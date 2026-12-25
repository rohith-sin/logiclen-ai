# Hackathon Tracker: LogicLens AI

Sarvam AI Year-End Hackathon, 25–29 December 2026 (IST).
Developer: Rohith Singothu (`rohith-sin`), solo. Track: Open Initiative.
Rules checked on 25 December 2026 against the [official page](https://www.sarvam.ai/year-end-hackathon#points) and [FAQ](https://www.sarvam.ai/year-end-hackathon/faq).

**Priority:** the working product comes first. Judges' review is 90% of the final score; the leaderboard is 10%.

**Integrity rules**

- Tick an item only when it is true and there is evidence for it.
- Never backdate or manufacture commits.
- Every Sarvam integration must power a real feature.
- No post is published without Rohith's approval.
- "Estimated" means our own count. "Approved" means it shows on the official leaderboard.

## Key dates (IST)

| When | What |
| --- | --- |
| 25 Dec, 12 AM | Hackathon and update form open |
| Daily, 12 AM | Daily post count resets |
| Daily, 12 AM – 8 AM | No update reviews. Otherwise a review takes about 3 hours |
| **30 Dec, 12 AM** | **Everything closes. This is the midnight that ends 29 December** |
| After 30 Dec | Winners announced on Discord and by email |

The final submission is separate from the update form. Its details will be shared on Discord before the close.

## Progress stage

Only the latest stage counts.

| Stage | Points | Official requirement | Reached |
| --- | --- | --- | --- |
| Started | 10 | Public repo exists and the code calls at least one Sarvam API | [ ] |
| Building | 30 | Core feature works: the live link does its main job, or a demo clip shows it | [ ] |
| Shipped | 50 | Final submission is in: README with setup steps, plus a working link or demo video | [ ] |

## Daily development checklist

### Every day

- [ ] Finish and test one meaningful piece of the product
- [ ] Check author and committer, then commit and push before midnight
- [ ] Update the trackers in this file
- [ ] Note any Sarvam issue under Product feedback
- [ ] Draft posts for real milestones and get them approved
- [ ] Send a leaderboard update if something changed (before about 9 PM for a same-day review)

### Day 1: Friday 25 December (Started)

- [x] Set up the local repository, Git identity and tracker
- [x] Settle the product idea, target user and track
- [x] Create a Sarvam API key and store it only in `.env`
- [x] Get the first real Sarvam API call working in the app
- [x] Create the public GitHub repository and push
- [x] Send the first leaderboard update (submitted by Rohith; approval not confirmed)
- [ ] Read the rules in Discord `#rules`, including any on AI tools and existing code

### Day 2: Saturday 26 December (Building)

- [ ] Core feature works from start to finish
- [ ] First public deployment
- [ ] Record a short clip of the core feature

### Day 3: Sunday 27 December (depth)

- [ ] Add the Sarvam integrations the product needs
- [ ] Start end-to-end language testing

### Day 4: Monday 28 December (polish)

- [ ] Finish the language matrix
- [x] Error, loading and empty states; mobile layout (done early, on 25 December)
- [ ] README complete and tested from a fresh clone
- [ ] Submit Sarvam product feedback

### Day 5: Tuesday 29 December (ship)

- [ ] Fixes only, no new features after midday
- [ ] Record and publish the demo video
- [ ] Final submission sent well before midnight
- [ ] Final leaderboard update sent by about 8 PM

## GitHub commit tracker

5 points per day with a commit, plus 15 for all five days.

| Date (IST) | Committed and pushed | Main commit | Hash | Estimated points |
| --- | --- | --- | --- | --- |
| 25 Dec | [x] | Phases 1 to 5: intent extraction, voice, C interpreter, comparison (`3d679c0`), the coding workspace (`a96e61e`), the three-way visualiser (`05da2e9`), then likely reasons and spoken feedback | `8339cc7` | 5 |
| 26 Dec | [ ] | | | 0 |
| 27 Dec | [ ] | | | 0 |
| 28 Dec | [ ] | | | 0 |
| 29 Dec | [ ] | | | 0 |
| All five days | [ ] | | | 0 |

Check before every push:

```bash
git log --format='%h | %an <%ae> | %cn <%ce> | %s' -10
```

## Sarvam product integration tracker

10 points each for the first three products that a feature really uses, then 5 each. These are the 11 products the hackathon counts.
Status: Not planned, Planned, Working, Verified (tested and visible in the public repo).

| Product | What it does | Purpose in our app | Code location | Status |
| --- | --- | --- | --- | --- |
| Sarvam 105B | Chat, reasoning, tool calling | Turns a student's explanation into structured intended logic | `backend/app/intent.py` | Verified |
| Token Factory | Open-weight LLMs on one API | Embeddings to find similar past mistakes | | Planned |
| Sarvam Prism | Yes/no, choice and score decisions with probabilities | Suggests the wrong idea behind a mistake, with a probability | `backend/app/misconceptions.py` | Verified |
| Saaras | Speech to text and speech translation | Voice explanations in Indian languages | `backend/app/transcription.py` | Verified |
| Bulbul | Text to speech | Speaks the explanation in the student's language | `backend/app/feedback.py` | Verified |
| Dictate | Speech to clean text | To decide | | Not planned |
| Mayura / Sarvam Translate | Translate, transliterate, detect language | Translates the explanation, with numbers and code checked | `backend/app/feedback.py` | Verified |
| Document AI | Parse, extract and translate documents | Read programming questions from documents | | Planned |
| Voice Agents | Build and deploy voice agents | To decide | | Not planned |
| Content Studio | Dubbing and voice cloning | To decide | | Not planned |
| Cowork | AI agents for work | To decide | | Not planned |

## Language testing matrix

2 points per Indian language that works in the app, up to 10 languages. English is not counted here.
These ten are supported by Sarvam speech to text, text to speech and translation. The columns may change once the product is defined.
Record Pass, Fail or N/A. A language counts only when its whole user journey passes.

| Language | Code | Text input | Voice input | Response | Voice output | End to end | Tested on |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Hindi | `hi-IN` | Pass (transcript) | Pass (synthetic) | Pass (code and numbers only) | Pass (checked with Saaras) | [ ] | 25 Dec |
| Bengali | `bn-IN` | | | | | [ ] | |
| Tamil | `ta-IN` | Pass (transcript) | Pass (synthetic) | Pass (code and numbers only) | Pass (checked with Saaras) | [ ] | 25 Dec |
| Telugu | `te-IN` | Pass (romanised and script) | Pass (synthetic, and one real speaker) | Pass (code and numbers only) | Pass (checked with Saaras) | [ ] | 25 Dec |
| Kannada | `kn-IN` | | | | | [ ] | |
| Malayalam | `ml-IN` | | | | | [ ] | |
| Marathi | `mr-IN` | | | | | [ ] | |
| Gujarati | `gu-IN` | | | | | [ ] | |
| Punjabi | `pa-IN` | | | | | [ ] | |
| Odia | `od-IN` / `or-IN` | | | | | [ ] | |

"Synthetic" means speech generated with Bulbul, through the real Saaras and Sarvam 105B APIs. English passed the same test. The only real speaker so far is Rohith, in Telugu on 25 December: two recordings were transcribed and he reported them as heard correctly. A third was rejected with an error, cause not yet known. No other language has had a real speaker.

**Odia codes:** use `od-IN` for speech to text (REST, Batch), text to speech, voice cloning, translation, transliteration and document digitization. Use `or-IN` for realtime speech to text, Dictate, dubbing and document translation. The wrong code is rejected.

## Leaderboard points calculator

| Category | How it is counted | Most available | Estimated now | Approved |
| --- | --- | --- | --- | --- |
| Progress | Latest stage only | 50 | 10 (Started) | 0 |
| Sarvam products | 3 × 10, then 5 each (11 products) | 70 | 40 (Sarvam 105B, Saaras, Prism, Bulbul, Translate) | 0 |
| Build streak | 5 × 5 days + 15 | 40 | 5 | 0 |
| Project score | Five criteria, 0–10 each | 50 | Set by reviewers | 0 |
| Indian languages | 2 × up to 10 | 20 | 0 | 0 |
| Live link | Once | 10 | 0 | 0 |
| Demo video | Once | 10 | 0 | 0 |
| README | Clear setup steps | 5 | 5 | 0 |
| Social posts | 4 × 5 a day × 5 days | 100 | 0 | 0 |
| Product feedback | Once | 10 | 0 | 0 |
| **Total** | | **365** | **60** | **0** |

All 60 points are for work already in the public repository. No language points are claimed yet, because no real speaker has completed the whole journey, and native speakers have not checked the translated wording.

**Our target is 345:** progress 50, seven Sarvam products 50, streak 40, project score 50, languages 20, live link 10, demo 10, README 5, posts 100 and feedback 10.

365 is arithmetic, not a target: it assumes all 11 products and 25 posts. The official page says there is no maximum.

### Project score self-review

| Criterion | Official question | Our honest score | Evidence or gap |
| --- | --- | --- | --- |
| Does it work? | Someone can use the main feature from start to finish | –/10 | |
| Sarvam depth | Sarvam is at the heart of the project, not one small call | –/10 | |
| Usefulness | Solves a real problem for a New Year resolution or the track | –/10 | |
| Originality | A fresh idea, or a new take on a known one | –/10 | |
| Polish | Easy to use, with a clear README and demo | –/10 | |

### Leaderboard update text

- **GitHub repo:** https://github.com/rohith-sin/logiclen-ai
- **Sarvam products:** Sarvam 105B, Saaras, Prism, Bulbul, Translate
- **Live link and demo video:** leave empty for now

> LogicLens AI helps programming students see whether a wrong program comes from a wrong idea or a wrong implementation. The first two parts work for "largest element in an array". Saaras turns a spoken explanation into a transcript that the student checks, and Sarvam 105B turns the confirmed text into structured intended logic. It is tested with synthetic Telugu, Tamil, Hindi and English speech so far. It keeps the student's mistakes, quotes their own words for each step and asks about anything they left out. A restricted interpreter now also runs the student's C code and records every step, without correcting it. A deterministic engine then compares the two with a verified solution, says whether the mistake is in the thinking or the code, and finds the smallest input that shows it. A web workspace brings this together: students speak or type, confirm their logic, write C and get a report with the exact line and input behind each mistake. The three runs then play side by side and pause where they part. Prism suggests the wrong idea behind the mistake, and Translate and Bulbul explain it aloud in Telugu, Tamil, Hindi or English.

### Leaderboard update log

| Sent (IST) | What changed | Estimated points | Approved points | Status |
| --- | --- | --- | --- | --- |
| By 25 Dec, time not recorded | First update | 60 for the repository at `8339cc7` | Not confirmed | Submitted by Rohith, waiting for confirmation |

## Social media post tracker

4 points per approved post, up to 5 a day. Every post must:

- describe real progress on this build
- tag **@SarvamAI** and **@SarvamForDevs**
- include **#SarvamYearEndHackathon**
- be approved by Rohith before publishing
- be added through the "Add a social post" form, one link at a time

Accepted platforms: X, LinkedIn, Instagram, Threads, YouTube, Facebook, Bluesky, Reddit, Medium, DEV, Hashnode.

| Date | Platform | Milestone | Rohith approved | Link | Sent to form | Points approved |
| --- | --- | --- | --- | --- | --- | --- |
| | | | [ ] | | [ ] | |

## Product feedback notes

10 points, once, through the [feedback form](https://tally.so/r/EqK2bo) using the registered email.

| Date | Product | What happened | Steps or request ID | Impact | Suggestion | Source |
| --- | --- | --- | --- | --- | --- | --- |
| 25 Dec | Several APIs | Odia is `od-IN` on some APIs and `or-IN` on others, and the other code is rejected | [Supported languages](https://docs.sarvam.ai/api/getting-started/supported-languages) | An app that chains APIs needs a code mapping for Odia | Accept both codes on every API | Read in docs, not yet reproduced |
| 25 Dec | Sarvam 105B | `reasoning_effort` had no effect with a JSON schema: `medium` used 0 reasoning tokens, against 4,095 for the same prompt as plain text | `POST /v2/chat/completions`, `response_format` `json_schema` or `text`, `reasoning_effort: medium`, `max_tokens: 4096` | Structured answers get no reasoning, and nothing says so | Support both together, or document it and return a warning | Observed once in a direct comparison |
| 25 Dec | Sarvam 105B | JSON schema output sometimes held corrupted text inside a string, such as `a[json:0]` in place of `a[i]` | Strict `json_schema`, temperature 0, code expressions in string fields | Valid JSON can still carry unusable values, so we validate and retry | Investigate constrained decoding of `[i]` inside strings | Observed several times in development |
| 25 Dec | Sarvam 105B | Default `max_tokens` is 2048 in the API reference but 16384 in the model list | API reference for chat completions, and `GET /v2/models` | Unclear when long answers get cut off | Publish one value | Read in docs and API |
| 25 Dec | Sarvam 105B | JSON fields sometimes contradict each other: it quoted "less than max" as the stated comparison but returned null for the words of that comparison | Strict `json_schema`, temperature 0, the same English sentence each time. Seen in about 3 of 20, 5 of 25, 0 of 30 and 1 of 50 runs | Answers vary at temperature 0, so we check for agreement and ask again | More repeatable output at temperature 0, or a seed that fixes it | Reproduced |
| 25 Dec | Saaras v4 | Key terms made it invent speech for a silent file. With `te-IN` it returned "a లో maximum value, b లో maximum value, …"; with `unknown` it returned "அதே மாதிரி a of i." at 0.12 probability. Without key terms, `unknown` returned nothing | 4 s of digital silence, `codemix`, programming key terms. The `unknown` result repeated 4 times out of 4 | A learner could be shown logic they never said | Return an empty transcript when there is no speech, or add a speech confidence value | Reproduced |
| 25 Dec | Saaras v4 | With a fixed `language_code`, silence and noise return a stray word ("ఆ."), and no probability is given to filter it | Silence, hiss and noise files with `te-IN` | Apps must give up the language hint to detect missing speech | Return a confidence value for fixed languages too | Reproduced |
| 25 Dec | Saaras v4 | MP4 audio is rejected when labelled `video/mp4`, although MP4 is listed as supported | Upload an AAC `.mp4` with the Python SDK, which takes the type from the file name | Confusing for apps that accept phone recordings | Accept `video/mp4` with an audio track, or explain it in the docs | Observed once |
| 25 Dec | Mayura | A spoken condition lost a number: "i less than n minus 1 is 1 less than 1" came back in Telugu and Tamil without one of the 1s | `modern-colloquial` and `code-mixed`, English to `te-IN` and `ta-IN` | A technical explanation can become wrong. Writing the condition as code between backticks avoided it in all our tests | Document how to protect code and terms, or add a "do not translate" marker | Observed in both languages |
| 25 Dec | Saaras v4 | "a of i" inside a Telugu sentence is often heard as "If i", even with it set as a key term | Synthetic Telugu speech, `codemix` | Spoken code needs manual correction | A mode or key terms for spoken code | Reproduced with synthetic speech |

## Deployment checklist

- [x] Hosting chosen: Vercel for the website and API, Supabase for usage counts, Render as fallback
- [ ] App deployed (see `DEPLOYMENT.md`)
- [ ] API key stored as a server-side environment variable, never sent to the browser
- [x] Rate limits and input size limits protect the Sarvam credits
- [x] Daily budget that a restart cannot reset (built and tested locally; the real database is not set up yet)
- [ ] Link opens in a private window with no login to our accounts
- [ ] Main feature works on the live link, on desktop and on a phone
- [ ] Microphone permission works over HTTPS (if voice input is used)
- [x] API failures and a used-up allowance show a helpful message (checked locally, repeat on the live link)
- [ ] Live link added to the README

## Security checklist

- [x] `.env` is ignored and has never been committed
- [x] `.env.example` lists variable names only
- [x] Repository history scanned for the API key and recordings (repeat before submission)
- [ ] No keys in screenshots, the demo video or posts

## Final submission checklist

- [ ] Final submission instructions read on Discord
- [x] One main track chosen: Open Initiative
- [ ] Team form completed, if entering as a team (all members must have registered on Luma)
- [ ] Discord `#rules` followed, including any AI disclosure rule
- [ ] Public repository up to date with all five days of commits
- [ ] README: problem, features, Sarvam products used, setup steps, live link, demo
- [ ] Setup steps tested from a fresh clone
- [ ] Live link working
- [ ] Demo video public and showing the product working
- [ ] Final submission sent before **12 AM IST on 30 December**
- [ ] Confirmation saved

## Phase report template

```text
Phase:
Features completed:
Tests passed:
Recommended Git commit:
Estimated points (not yet approved):
Officially approved points:
Remaining scoring opportunities:
Suggested social media update (needs approval):
```
