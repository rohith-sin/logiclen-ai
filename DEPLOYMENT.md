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

Take the balance in the Sarvam dashboard, keep a reserve, and divide the rest by the number of days the site must work. Check the balance daily and lower the budget if needed. Each kind of call also has its own daily count, so one feature cannot use everything.

| Action | Reserved |
| --- | --- |
| Read one explanation | ₹0.04 |
| Likely reason | ₹0.005 |
| 30 seconds of recording | ₹0.25 |
| One spoken explanation, translated | About ₹0.70 |
| One spoken explanation in English | About ₹0.35 |

When the budget is used up, Try example still works. It uses the logic that Sarvam 105B really returned for that example earlier, says so on screen, and runs the comparison live.

## Step-by-step setup

For someone who has never used Supabase or Vercel. Do the parts in order. **Nothing is public until part F.** Parts D and F each need a separate decision.

Commands are for Windows PowerShell. Open it in the project folder: in File Explorer, open `logicLen-ai`, click the address bar, type `powershell` and press Enter.

Keep three secrets in a password manager: the Sarvam key, the Supabase secret key and the cron secret. Never paste them into a chat, a commit, a screenshot or a video. Button names can change slightly over time.

### A. Supabase: the database that counts usage (10 minutes)

**A1. Create the project**

1. Open <https://supabase.com/dashboard> and choose **Sign up**. Using GitHub is quickest.
2. If it asks for an organisation, give it any name and choose the **Free** plan.
3. Choose **New project** and fill in:

   | Field | Enter |
   | --- | --- |
   | Name | `logiclens-ai` |
   | Database password | Choose **Generate**, then save it in your password manager |
   | Region | **South Asia (Mumbai)**. If it is not offered, Singapore |

4. Choose **Create new project** and wait until it is ready, about two minutes.

**A2. Create the counters**

1. In PowerShell, copy the setup file:

   ```powershell
   Get-Content supabase\usage.sql -Raw | Set-Clipboard
   ```
2. In Supabase, open **SQL Editor** in the left sidebar and start a new query.
3. Click in the large text box, press **Ctrl+V**, then choose **Run**. It must finish without a red error. If it warns about a destructive operation, that is the part that deletes counts older than three days, so continue. Running the file twice is safe.

**A3. Check the counters**

1. Delete the text in the box, paste this and choose **Run**:

   ```sql
   select public.take_usage('[{"period":"test","name":"budget","amount":1,"cap":1}]');
   ```
2. The result must be `NULL`.
3. Choose **Run** again. Now it must be `budget`, which means the limit refused the second request. If it is `NULL` again, stop: the protection does not work.

**A4. Copy two values**

1. Choose **Connect** at the top of the project. Copy the project URL. It looks like `https://abcdefgh.supabase.co`.
2. Open **Settings** (the gear), then **API Keys**. In the secret keys section, create a key named `logiclens` if there is none, and copy it. It starts with `sb_secret_`.
3. Do not use a key that starts with `sb_publishable_` or `eyJ`.

**A5. Try them on your own computer**

1. Open the file `.env` in the project folder with Notepad or VS Code. Add these two lines with your own values, without quotes or spaces, and save:

   ```text
   SUPABASE_URL=https://abcdefgh.supabase.co
   SUPABASE_SECRET_KEY=sb_secret_your_key
   ```
2. Stop the backend with **Ctrl+C** and start it again.
3. Open <http://127.0.0.1:8000/health>. It must show `"usage_kept_in":"database"`. This only means that the two values were found.
4. Now prove the connection. On <http://localhost:5173>, open any problem, write a line such as `printf("%d", 1);` and choose **Run code**. This costs nothing. Then run this in the Supabase SQL Editor:

   ```sql
   select name, used from private.usage order by created_at desc limit 5;
   ```

   There must be a row named `runs`. If not, check the two values in `.env`.

### B. Vercel account (5 minutes)

1. Open <https://vercel.com/signup>, choose the **Hobby** plan, enter your name and choose **Continue with GitHub**.
2. If it offers to import a repository, **do not**. Close that page. The first deployment of a new project goes to its public address, so the protection must be on first.

### C. An empty, private project (10 minutes)

**C1. Create it.** Run these one at a time in PowerShell. If the first asks to install the `vercel` package, type `y`.

```powershell
npx vercel login
```

```powershell
npx vercel project add logiclens-ai
```

```powershell
npx vercel link
```

For `link`: confirm the folder, choose your own account, choose to link to an **existing** project and enter `logiclens-ai`. If it asks to connect the Git repository, answer **no**.

**C2. Lock it**

1. Open <https://vercel.com/dashboard> and choose the project `logiclens-ai`.
2. Open **Settings**, then **Deployment Protection**.
3. Under **Vercel Authentication**, turn the switch on, choose **All Deployments** and choose **Save**.
4. Reload the page and check that it still says **All Deployments**. If you cannot choose it, stop here.

**C3. Make the cron secret.** This copies a random text without showing it. Save it in your password manager.

```powershell
[guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N") | Set-Clipboard
```

**C4. Enter the environment variables**

1. In the same project, open **Settings**, then **Environment Variables**.
2. Add the six variables below, one at a time. Put the first column in **Name** and the value in **Value**. For the environments, tick **Production** and **Preview**. Choose **Save**.

   | Name | Value | Type |
   | --- | --- | --- |
   | `SARVAM_API_KEY` | Your Sarvam key, the same as in `.env` | Secret |
   | `SUPABASE_URL` | The URL from A4 | Config |
   | `SUPABASE_SECRET_KEY` | The `sb_secret_` key from A4 | Secret |
   | `CRON_SECRET` | The random text from C3 | Secret |
   | `DAILY_BUDGET_RUPEES` | The most to spend in a day, as a number only, such as `20` | Config |
   | `TRUSTED_PROXIES` | `1` | Config |

3. Check the names letter by letter. The list must show all six, for both environments.

Stop here until the private deployment is approved.

### D. Private deployment (needs approval)

1. Run:

   ```powershell
   npx vercel deploy
   ```
2. Open the address it prints. It must ask you to sign in to Vercel, and then show LogicLens.
3. Open every address listed for the deployment in a private window. None may show LogicLens. If one does, go back to C2 before anything else.

### E. Preview checks

Go through the list in the next section. After changing a variable or the code, deploy again: a running deployment never picks up changes.

### F. Go public (needs a second approval)

1. Look at the credit balance in the Sarvam dashboard and set `DAILY_BUDGET_RUPEES`.
2. In **Settings, Deployment Protection**, change **All Deployments** to **Standard Protection** and save. Only the production address is then open.
3. Run:

   ```powershell
   npx vercel deploy --prod
   ```
4. Open the production address in a private window, and on a phone with mobile data. Choose **Try example**, then record one explanation.

### Common problems

| What you see | Likely cause |
| --- | --- |
| `"usage_kept_in":"nowhere"` | `SUPABASE_URL` or `SUPABASE_SECRET_KEY` is missing in this environment. Add it and deploy again |
| `"daily_budget_set":false` | `DAILY_BUDGET_RUPEES` is missing |
| "Today's Sarvam AI allowance cannot be checked" | The database did not answer. Check the two Supabase values, and that the project is not paused |
| "The AI and voice features are not set up on this server" | The database or the budget is missing |
| "LogicLens has used its Sarvam AI allowance for today" | The budget is used up, or is `0` |
| "The speech service is not available", or another service | The Sarvam key is wrong, or the account has no credits |
| The microphone does nothing | Use the `https://` address and allow the microphone for this site |
| The build fails | Copy the message without keys. A site that is already public keeps working |

## Preview checks

- [ ] `/api/v1/health` shows the key and budget as set, and `"usage_kept_in": "database"`. This shows settings, not a working connection
- [ ] After one **Run code**, `private.usage` has a new count in `runs`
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

## Remaining risks

- **One visitor can use up the voice.** A visitor may make 80 paid calls a day, and 80 spoken explanations a day are shared by everyone. Money stays inside the budget, but others could lose the voice for that day. `VISITOR_SARVAM_PER_DAY` lowers it.
- **Slow answers from Sarvam.** Vercel stops a request after 60 seconds, but reading one explanation may take up to three calls of up to 45 seconds each. The student then sees "The server had a problem. Try again."
- **Repeated requests.** After a server error or a busy answer from Sarvam, the Sarvam SDK sends a call again without reserving its price again. If Sarvam charged for a failed call, that would not be counted.
- **Code still runs when the database is down.** Only the limit per minute holds then. No credits are at risk.

## Render as a fallback

The same code runs on Render. Its free server has 0.1 of a processor and sleeps after 15 minutes, so the first answer can take about a minute and comparisons are slow.

1. Create a Web Service from the repository, with root directory `backend` and region Singapore.
2. Build command: `pip install -r requirements.txt`. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Health check path: `/health`.
3. Set the same variables. Check the right value of `TRUSTED_PROXIES` first: two devices on different networks must be counted separately.
4. Set `ALLOWED_ORIGINS` to the website's address.
5. Build the website with `VITE_API_URL` set to the Render address, and add that address to `connect-src` in `vercel.json`.
6. The daily check must be called from somewhere else, or skipped.
