# Demo guide

Scripts for a recording or a live tour. Drafts by the project; nothing here has been published.

## Before recording

1. Start the backend and the website, or open the live site.
2. Use a clean browser profile, 1440 x 900 or larger, at 100% zoom. Close other tabs and hide bookmarks.
3. Never show `.env`, a terminal with a key, or the Sarvam dashboard.
4. Run the chosen problem once before recording. Reading an explanation takes a few seconds, and a second run of the same report is quicker.
5. If you speak on screen, record in a quiet room and check the transcript before confirming it. Real voices have been tested very little.

## 40 seconds: Try example

Use **Try example** on the home page. It is a real run and needs no typing.

| Time | On screen | Say |
| --- | --- | --- |
| 0:00 | Home page | "Your program is wrong. But is the bug in your code, or in your thinking?" |
| 0:05 | Try example starts, steps appear | "A student explains the algorithm in Telugu and English. Sarvam 105B turns it into steps, with the student's own words beside each one." |
| 0:14 | Report opens | "LogicLens runs the idea and the C code on 568 inputs. The idea passed all of them. The code failed 141." |
| 0:22 | Watch all three run, Jump to the difference | "Here they part. The loop stops one element early, so 9 is never checked." |
| 0:31 | Hear it explained, in Telugu | Let the voice play. |
| 0:37 | Logo | "LogicLens. Debug your thinking. Understand your code." |

## 90 seconds: your own voice

Use Linear Search. The idea is right and the code forgets one word, which is a mistake every student has made.

1. **Problem (10 s).** "Print the index of the first match, or -1."
2. **Speak (20 s).** Choose *Telugu, Telugu-English*, press Speak and say the explanation below. Fix any misheard word on screen and say why: "I check what it heard. LogicLens never corrects my logic for me."
3. **Confirm (10 s).** Point at the quotes, then at the step *After a match: stop*. "I said that I stop."
4. **Code (10 s).** Paste the code below. It has no `break`.
5. **Report (15 s).** "My idea passed every input. My code gives the last match instead of the first, and only when the target appears twice."
6. **Three runs (15 s).** Show the first `3` found by all three, then the code going on alone.
7. **Fix (10 s).** Add `break`, analyse again: no mistake found, XP earned.

## Three minutes: for judges

1. **The problem (20 s).** Online judges say *wrong answer*. They cannot say whether the student had the wrong idea or typed it wrongly, and those need opposite help.
2. **The 90-second tour above.**
3. **A wrong idea (30 s).** On Largest Element, type: "I set max to 0. I go through every element. If it is greater than max, I update max. I print max." Write exactly that in C. The code matches the idea, so LogicLens says the mistake is in the thinking, and finds an array of negative numbers that shows it.
4. **Memory (15 s).** Mistake memory: what goes wrong most, and the next problem it suggests. "All from my own attempts, stored only in my browser."
5. **Why it can be trusted (25 s).** "No language model decides the verdict. All three versions run in the same restricted interpreter, on the same inputs. Prism's reason is marked as a suggestion, with its probability."

## Material

### Telugu-English explanation for Linear Search

> Index zero nunchi last element varaku chusta. Element target ki equal aithe, aa index print chesi akkade aagipotha. Loop motham ayyaka dorakakapothe, minus one print chesta.

It avoids "a of i", which is often misheard.

Code with one intended mistake (no `break`):

```c
int pos = -1;
for (int i = 0; i < n; i++) {
    if (a[i] == target) {
        pos = i;
    }
}
printf("%d", pos);
```

Expected: *The mistake is in your code. Your code gives the last match instead of the first.* 243 inputs tested, 54 failed.

### Telugu-English explanation for Largest Element

> Modati element ni max ga teesukunta. Index one nunchi chivari element varaku velthanu. Prathi element max kante peddadi aithe, max ni aa element tho update chesta. Chivariki max print chesta.

Code with one intended mistake (`n - 1`):

```c
int max = a[0];
for (int i = 1; i < n - 1; i++) {
    if (a[i] > max) {
        max = a[i];
    }
}
printf("%d", max);
```

Expected: *Your loop stops before the final element.* 568 inputs tested, 141 failed. On `[3, 5, 2, 9]` the three runs stay together until index 3. Then the expected logic and the thinking read 9, while the code's condition `i < n - 1` is false, and playback pauses there.

## Questions judges may ask

**Is this a wrapper around a chatbot?** No. The model only writes down what the student said, with quotes that the server checks. The verdict and causes come from running programs.

**What if the model reads the explanation wrongly?** The student sees each step beside their own words and confirms it before anything is compared.

**Is it safe to run student code?** It is never compiled. A small interpreter runs it with limits on steps and output.

**Why Sarvam?** Students explain algorithms in mixed Indian languages. Saaras keeps that speech as it was said, Sarvam 105B reads it, and Mayura and Bulbul answer in the same language.

**What has not been proven?** One real speaker so far, in Telugu. Other languages were tested with synthetic speech. Passing every tested input is strong evidence, not a proof.
