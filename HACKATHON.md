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

- [x] Core feature works from start to finish (locally, on 25 December)
- [ ] First public deployment
- [ ] Record a short clip of the core feature

### Day 3: Sunday 27 December (depth)

- [x] Add the Sarvam integrations the product needs (done early: five products)
- [ ] Start end-to-end language testing with real speakers

### Day 4: Monday 28 December (polish)

- [ ] Finish the language matrix
- [x] Error, loading and empty states; mobile layout (done early, on 25 December)
- [x] README tested from a fresh clone (25 December, on Windows)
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
| 25 Dec | [x] | Phases 1 to 5: intent extraction, voice, C interpreter, comparison (`3d679c0`), the coding workspace (`a96e61e`), the three-way visualiser (`05da2e9`), then likely reasons and spoken feedback, four more problems, eleven languages and progress | `aeae75d` | 5 |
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
Record Pass, Fail or N/A.

| Language | Code | Text input | Voice input | Spoken feedback | Native speaker | End to end | Tested on |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Hindi | `hi-IN` | Pass | Pass (synthetic) | Pass (checked with Saaras) | No | [ ] | 25 Dec |
| Bengali | `bn-IN` | Pass | Pass (synthetic) | Pass (checked with Saaras) | No | [ ] | 25 Dec |
| Tamil | `ta-IN` | Pass | Pass (synthetic) | Pass (checked with Saaras) | No | [ ] | 25 Dec |
| Telugu | `te-IN` | Pass | Pass (synthetic, and one real speaker) | Pass (checked with Saaras) | Recordings only | [ ] | 25 Dec |
| Kannada | `kn-IN` | Pass | Pass (synthetic) | Pass (checked with Saaras) | No | [ ] | 25 Dec |
| Malayalam | `ml-IN` | Pass | Pass (synthetic) | Pass (checked with Saaras) | No | [ ] | 25 Dec |
| Marathi | `mr-IN` | Pass | Pass (synthetic) | Pass (checked with Saaras) | No | [ ] | 25 Dec |
| Gujarati | `gu-IN` | Pass | Pass (synthetic) | Pass (checked with Saaras) | No | [ ] | 25 Dec |
| Punjabi | `pa-IN` | Pass | Pass (synthetic) | Pass (checked with Saaras) | No | [ ] | 25 Dec |
| Odia | `od-IN` | Pass | Pass (synthetic) | Pass (checked with Saaras) | No | [ ] | 25 Dec |

Every step passes with synthetic speech. *End to end* is ticked only when a person has completed the whole journey in that language in the app. The website itself is in English.

"Synthetic" means speech generated with Bulbul, through the real Saaras and Sarvam 105B APIs. English passed the same test. The only real speaker so far is Rohith, in Telugu on 25 December: two recordings were transcribed and he reported them as heard correctly. A third was rejected with an error. Its cause cannot be known, because nothing was kept. No other language has had a real speaker.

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

The 60 points are for work already in the public repository. The estimate did not change with the push on 25 December, because that work adds no new product or stage.

Languages could add up to 20. The code supports ten Indian languages and passes with synthetic speech. We claim none until a person has completed the journey, or the organisers confirm that this kind of test counts. Telugu is the easiest: Rohith can do it.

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

The work it describes was pushed on 25 December:

> LogicLens AI shows programming students whether a bug comes from their idea or from their code. They explain an algorithm aloud in their own language, write it in C, and see the exact step where the two part. Saaras turns speech into a transcript that the student corrects. Sarvam 105B turns it into steps, quoting the student's own words, never fixing a mistake, and asking about anything left out. A restricted interpreter then runs a verified solution, the student's logic and their C code on the same inputs. The verdict comes from those runs, not from a language model. The report shows the cause, the line and the simplest failing input, and the three runs play side by side and pause where they part. Prism suggests the wrong idea behind the mistake, and Mayura and Bulbul explain it aloud. It works for five problems: largest element, linear search, second largest, binary search and bubble sort. Ten Indian languages and English are supported, tested with synthetic speech and one real Telugu speaker so far. A mistake memory in the browser shows what keeps going wrong and what to practise next.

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

### Drafts, waiting for approval

Publish each on a day when it is true, with a picture or clip from the app. Nothing here has been posted.

**1. The idea** (any day, with the report picture)

> A wrong program can come from a wrong idea or from a slip in the code. Judges only say "wrong answer".
> I am building LogicLens AI: explain your algorithm aloud in Telugu-English, write it in C, and see the exact step where your thinking and your code part.
> Built with @SarvamAI @SarvamForDevs #SarvamYearEndHackathon

**2. A lesson from building it** (technical readers)

> The hardest rule in LogicLens: never fix the student's logic. A language model wants to complete a half-said algorithm.
> So Sarvam 105B must quote the student for every step, the server checks the quote, and anything not said becomes a question.
> @SarvamAI @SarvamForDevs #SarvamYearEndHackathon

**3. Five problems** (after the push, with the three-runs clip)

> LogicLens now handles linear search, binary search, second largest and bubble sort. All three versions run side by side: the right logic, what you meant, and what you wrote. Playback stops where they part.
> No model decides the verdict. It comes from running the programs.
> @SarvamAI @SarvamForDevs #SarvamYearEndHackathon

**4. Languages** (after the push)

> LogicLens can now listen and answer in ten Indian languages and English, using Saaras, Mayura and Bulbul.
> Honest status: tested with synthetic speech, and with one real speaker in Telugu. If you speak Kannada, Malayalam, Marathi, Bengali, Gujarati, Punjabi, Odia, Tamil or Hindi, I would love your corrections.
> @SarvamAI @SarvamForDevs #SarvamYearEndHackathon

**5. Launch** (only when the site is public)

> LogicLens AI is live: [link]. Press Try example, no sign-up. It takes under a minute to see why a student's loop missed the last element.
> @SarvamAI @SarvamForDevs #SarvamYearEndHackathon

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
| 25 Dec | Sarvam 105B | With a JSON schema and longer prompts, some answers never ended: the text ran on until `max_tokens` | Strict `json_schema`, temperature 0, the same prompt fails the same way. A complete JSON example in the prompt, a lower `max_tokens` and a retry at 0.2 solved it | Slow failures that are paid for | Stop when the JSON object is complete, or document that an example is needed | Observed several times in development |
| 25 Dec | Sarvam 105B | Asked to copy the student's exact words, it translated a Marathi word to "smaller", and wrote a Malayalam quote in Telugu letters | Structured extraction with evidence fields. Naming the script in the prompt fixed both | Quotes that should be checked against the source do not match it | Keep the source script and language in copied text | Observed once each |
| 25 Dec | Bulbul and Saaras | Short lists were heard wrongly in a round trip: Odia "1, 2" came back as "ଏ 2" and Gujarati "1, 2" as "A12" | Bulbul speech, transcribed by Saaras v4. We cannot tell which of the two is at fault | Numbers in technical speech need care | Check how digits between commas are spoken and heard | Observed once each, synthetic speech |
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
- [x] Setup steps tested from a fresh clone (Windows)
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
