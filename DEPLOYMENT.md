# Deployment

Nothing is deployed yet. This file says how it will be done and what protects the credits.

## Shape

One Vercel project serves the website and the API from the same address. Supabase keeps the usage counts.

| Part | Where | Configuration |
| --- | --- | --- |
| Website (`frontend/`) | Vercel Hobby, static files | `site` in [`vercel.json`](vercel.json) |
| API (`backend/`) | Vercel Python Function, Mumbai, Python 3.12 | `api` in [`vercel.json`](vercel.json), [`backend/.python-version`](backend/.python-version) |
| Usage counts | Supabase Free, Mumbai | [`supabase/usage.sql`](supabase/usage.sql) |

Paths under `/api/` go to the API and everything else to the website. Browser requests stay on one address, so no other website needs to be allowed.

Vercel calls this layout Services, and it is in beta. The configuration has been built with Vercel's own tool on a computer, without an account. Automatic deployment on every push is off in `vercel.json`.

## Free limits that matter

Read on 25 December 2026 in the providers' own documentation.

| Limit | Value | What keeps us inside it |
| --- | --- | --- |
| Vercel processor time | 4 hours a month | Each comparison runs once, 400 runs a day per visitor, 3,000 a day in total |
| Vercel request size | 4.5 MB | Recordings are limited to 4 MB |
| Vercel function time | 300 seconds | Set to 60 seconds |
| Vercel scheduled jobs | Once a day on Hobby | One daily check |
| Supabase database | 500 MB, 2 active projects | Counts older than three days are deleted |
| Supabase pausing | After about a week of low activity | The daily check uses the database. Supabase does not say how much activity is enough, so watch for its warning email |
| Sarvam credits | Whatever is left in the account | `DAILY_BUDGET_RUPEES` |

3,000 runs a day is a ceiling against abuse, not a promise: 4 hours of processor time will not last a month at that rate. If a free limit is passed, Vercel can stop the project for up to 30 days.

## What protects the credits

1. Every paid call first reserves its price from the day's budget in the database. The database takes the budget and the visitor's count together or not at all, so simultaneous requests cannot pass the limit.
2. The counts are in Supabase, so a restart, a new deployment or a second server does not reset them.
3. If the database does not answer, paid calls are refused. Running and comparing code still works.
4. A hosted server with no database or no budget set makes no paid calls at all.
5. One visitor may make 80 paid calls a day and 8 to 12 requests a minute.
6. Requests sent by other websites are refused by the server itself. This is an extra, because a script can avoid it. Items 1 to 5 hold without it.
7. Only text from a real report can be classified or spoken.
8. Visitor addresses are never stored. The database sees a keyed hash that changes every day.

Prices are estimates from the public price list, rounded up, without GST. Sarvam's own balance is the truth. The price of Sarvam 105B is introductory until the end of 2026, so check it in January and set `CHAT_CALL_RUPEES`.

### Choosing the budget

On 25 December 2026 the balance was about ₹1,035, of which ₹500 is kept for judging and emergencies. The first public budget is **₹60 a day**. If every day reached it, the other ₹535 would last nearly nine days, so check the balance daily and lower it after 29 December if needed. Each kind of call also has its own daily count, so one feature cannot use everything.

Take the remaining balance, keep some for the demo recording, and divide the rest by the number of days the site must work, including the judging days after 29 December.

| Action | Reserved |
| --- | --- |
| Read one explanation | ₹0.04 |
| Likely reason | ₹0.005 |
| 30 seconds of recording | ₹0.25 |
| One spoken explanation, translated | About ₹0.70 |
| One spoken explanation in English | About ₹0.35 |

When the budget is used up, Try example still works. It uses the logic that Sarvam 105B really returned for that example earlier, says so on screen, and runs the comparison live.

## Environment variables

Set these in Vercel under Settings, Environment Variables, for Preview and Production. Never put them in the repository or in a name that starts with `VITE_`, because those are sent to the browser.

| Name | Secret | Value |
| --- | --- | --- |
| `SARVAM_API_KEY` | Yes | From the Sarvam dashboard |
| `SUPABASE_URL` | No | `https://<project>.supabase.co` |
| `SUPABASE_SECRET_KEY` | Yes | Starts with `sb_secret_` |
| `CRON_SECRET` | Yes | A random text of 32 characters or more |
| `DAILY_BUDGET_RUPEES` | No | `60` to start with |
| `TRUSTED_PROXIES` | No | `1` |

## Account setup

### Supabase

1. Sign up at <https://supabase.com/dashboard> and stay on the Free plan.
2. Create a project named `logiclens-ai`. Choose **South Asia (Mumbai)** as the region. If it is not offered, choose Singapore. Let it generate the database password and save it in a password manager.
3. Open **SQL Editor**, paste all of [`supabase/usage.sql`](supabase/usage.sql) and run it. It should finish without errors.
4. Run `select public.take_usage('[{"period":"test","name":"budget","amount":1,"cap":1}]');` twice. The first answer must be `NULL` and the second `budget`.
5. Open **Settings, API Keys** and create a secret key. Copy it and the project URL to your local `.env` as `SUPABASE_SECRET_KEY` and `SUPABASE_URL`. Do not use the keys that begin with `eyJ`.
6. Restart the local backend. <http://127.0.0.1:8000/health> must show `"usage_kept_in": "database"`.

### Vercel

1. Sign up at <https://vercel.com/signup> with GitHub and choose the **Hobby** plan. It needs no payment card for this project.
2. **Stop there.** Do not import the repository. The first deployment of a new project goes to its public address.

## Deploying, after approval

1. Sign in on this computer: `npx vercel login`.
2. Create an empty project without deploying: `npx vercel project add logiclens-ai`, then `npx vercel link`.
3. In the project's **Settings, Deployment Protection**, turn on Vercel Authentication for **All Deployments**. The site is then private even at its public address. If the option is missing, stop and decide again.
4. Add the environment variables.
5. Deploy: `npx vercel deploy`.
6. Do the preview checks below.
7. To go public, after a second approval: change the protection to **Standard Protection** and run `npx vercel deploy --prod`.

## Preview checks

- [ ] `/api/v1/health` shows the key and budget as set, and `"usage_kept_in": "database"`
- [ ] The API runs in Mumbai: the `x-vercel-id` header of an answer contains `bom1`
- [ ] A visitor's requests are counted under one name in `private.usage`, and a phone on mobile data gets another name
- [ ] Speed: `python scripts/benchmark.py <address> --paid`, once after an idle hour and once warm
- [ ] Try example on all five problems, playback, likely reasons and spoken feedback in every language
- [ ] A recording from a real phone and from a computer. Audio conversion on Vercel is untested until then
- [ ] An upload just under 4 MB is accepted and a larger one gets a clear message
- [ ] With `DAILY_BUDGET_RUPEES=0`, Try example works and says what is missing
- [ ] `/api/v1/daily` answers 401 without the secret
- [ ] An own attempt appears in the dashboard and is still there after a refresh
- [ ] Laptop and phone layouts, with no errors in the browser console

## If something goes wrong

- **Credits are being used too fast:** set `DAILY_BUDGET_RUPEES` to `0` and deploy again, or disable the key in the Sarvam dashboard, which works at once.
- **A bad deployment:** `npx vercel rollback`.
- **Vercel stops the project:** use the fallback below.

## Render as a fallback

The same code runs on Render. Its free server has 0.1 of a processor and sleeps after 15 minutes, so the first answer can take about a minute and comparisons are slow.

1. Create a Web Service from the repository, with root directory `backend` and region Singapore.
2. Build command: `pip install -r requirements.txt`. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Health check path: `/health`.
3. Set the same variables. Check the right value of `TRUSTED_PROXIES` first: two devices on different networks must be counted separately.
4. Set `ALLOWED_ORIGINS` to the website's address.
5. Build the website with `VITE_API_URL` set to the Render address, and add that address to `connect-src` in `vercel.json`.
6. The daily check must be called from somewhere else, or skipped.
