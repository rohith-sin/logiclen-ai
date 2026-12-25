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

## Step-by-step setup

Do the parts in order. Parts A, B and C need your accounts, so only Rohith can do them. Nothing is public until part F. Commands are for PowerShell, from the `logicLen-ai` folder.

Never paste a key into a chat, a screenshot, a commit or the video.

### A. Supabase (about 10 minutes)

1. Sign up at <https://supabase.com/dashboard> and stay on the **Free** plan.
2. Choose **New project**. Name: `logiclens-ai`. Region: **South Asia (Mumbai)**, or Singapore if Mumbai is not offered. Let it generate the database password and save it in a password manager.
3. When the project is ready, open **SQL Editor**. Copy the whole file and paste it there:

   ```powershell
   Get-Content supabase\usage.sql -Raw | Set-Clipboard
   ```

   Choose **Run**. It should end without an error. Running it again is safe.
4. Test it. Run this **twice** in the SQL Editor:

   ```sql
   select public.take_usage('[{"period":"test","name":"budget","amount":1,"cap":1}]');
   ```

   The first answer must be `NULL` and the second `budget`. If both are `NULL`, stop: the limit does not work.
5. Open **Settings, API Keys** and create a **secret** key, which starts with `sb_secret_`. Do not use keys that start with `eyJ` or `sb_publishable_`.
6. Add two lines to `.env` on your computer, with your own values. The address is on the project's **Connect** dialog.

   ```text
   SUPABASE_URL=https://<project>.supabase.co
   SUPABASE_SECRET_KEY=sb_secret_...
   ```
7. Restart the backend and open <http://127.0.0.1:8000/health>. It must show `"usage_kept_in":"database"`.

### B. Vercel account (about 5 minutes)

1. Sign up at <https://vercel.com/signup> with GitHub and choose **Hobby**. This project needs no payment card.
2. **Do not import the repository on the website.** The first deployment of a new project goes to its public address.

### C. Create the project, still empty (about 10 minutes)

1. Sign in and create the project:

   ```powershell
   npx vercel login
   ```

   ```powershell
   npx vercel project add logiclens-ai
   ```

   ```powershell
   npx vercel link
   ```

   Choose the existing project `logiclens-ai`. If it asks to connect the Git repository, answer **no**.
2. On the website, open the project, then **Settings, Deployment Protection**. Turn on **Vercel Authentication** and choose **All Deployments**. Only you can then open the site, even at its public address. If that choice is missing, stop here.
3. Make a random text for `CRON_SECRET`. This copies it without showing it:

   ```powershell
   [guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N") | Set-Clipboard
   ```
4. In **Settings, Environment Variables**, add the six variables from the table above for **Production** and **Preview**. Mark the three secret ones as secret.

### D. Private preview (needs approval)

1. Deploy:

   ```powershell
   npx vercel deploy
   ```
2. Open the address it prints. It must ask you to sign in. Open it again in a private window: it must **not** show LogicLens. If it does, set the protection again before anything else.

### E. Preview checks

Go through the list below. Fix and deploy again until every line is ticked.

### F. Go public (needs a second approval)

1. Check the Sarvam balance and set `DAILY_BUDGET_RUPEES`.
2. Change the protection to **Standard Protection**, which leaves only the public address open.
3. Deploy:

   ```powershell
   npx vercel deploy --prod
   ```
4. Open the public address in a private window and on a phone with mobile data. Press **Try example**, then record one explanation.
5. Add the address to the README and to the leaderboard form.

### Common problems

| What you see | Likely cause |
| --- | --- |
| `"usage_kept_in"` is not `"database"` | `SUPABASE_URL` or the key is missing in this environment. Add it and deploy again |
| `"daily_budget_set": false` | `DAILY_BUDGET_RUPEES` is missing, so paid calls are refused |
| Every explanation is refused, but running code works | The database did not answer. Check that the Supabase project is not paused |
| A changed variable has no effect | Variables apply only to new deployments. Deploy again |
| The microphone does nothing | Open the `https://` address and allow the microphone for this site |
| The build fails | Copy the message without keys. The site that is already public is not affected |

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
