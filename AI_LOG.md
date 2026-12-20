# AI log

I built WikiPulse with Claude Code. We worked in small steps: it explained a step, I approved it, it wrote the code and tests, and I made the commit. The app itself uses Google Gemini for the summary and the vandalism opinions.

These are five real moments from the work.

## 1. The vandalism rules passed their tests but were wrong on live data

**Asked:** cheap rules that pick out suspicious edits before any AI is called.

**Kept:** the design. Each rule is a small class, and signs are either strong or weak.

**The AI was wrong:** all its tests passed, because it had written both the rules and the made-up edits that tested them. On the live stream, the rules flagged normal work:

- quick edits on Wikidata, where every small field is saved as its own edit
- people clearing their own user pages
- the colour code `#ffffff`, which one rule read as someone typing "ffffff"
- one busy editor, who got a new flag for every edit and filled the panel

**Changed:** Wikidata is left out of the repeat-edit rule, people's own pages and colour codes are skipped, and a run of quick edits gets one flag. In five minutes of live edits, that last change cut 17 flags to 7.

**Why:** too many false alarms would make the panel useless. Tests only check the cases someone thought of, so after this, changes to the rules were also run on live data.

## 2. The AI summary was correct but not useful

**Asked:** a short, plain-English summary of what is busy now.

**Kept:** sending Gemini a few statistics instead of raw edits, and telling it never to guess why a page is busy.

**Changed, twice:** the first real summary listed eight pages, including Wikidata item codes that mean nothing to a reader. It now gets Wikipedia articles only and names three at most. Later, I asked another AI to review a screenshot, and it pointed out the summary saying 883 edits a minute beside a live card saying 1,626. Both were right for their own time, but it looked like a bug, so the summary no longer gives numbers.

**Why:** a summary has to be easy to read, and it should not seem to disagree with the rest of the page.

## 3. Gemini stated things that were not in the data

**Asked:** a short reason for each suspicious edit, and the names of the busiest articles.

**The AI was wrong:** one reason said an edit was made "by a bot", but we had not sent that information. In another run, it misspelled a Marathi page title by using a letter from a different alphabet.

**Kept and changed:** the reasons stay, but the dashboard labels them "AI opinion". The AI can clear a weak sign but never a strong one. The list of top pages comes from the data and not from the AI. The misspelling can still happen, so it is listed in the README as a known limit.

**Why:** an AI answer can sound certain and still be wrong, so the app must not depend on it.

## 4. I rejected parts of the interface

**Asked:** a cleaner dashboard with proper icons.

**Rejected:** Claude put text beside the icons. I asked for icons alone, with the text shown on hover.

**Changed:** when I paused the feed, a floating "Show 46 new edits" button still covered it. I asked why. It worked as designed, but it was distracting for someone who had just pressed pause. Now a quiet line says "Paused. 46 new edits waiting." and the button only appears after scrolling down.

**Why:** these problems only showed up when I used the dashboard myself. No test would have failed.

## 5. A number that looked like a bug but was not

**Asked:** why edits per minute jumped from 871 to 1,634. It could have been duplicates, or old edits counted again after a reconnect. The same AI review suggested getting evidence before changing any code, and I agreed.

**What we did:** Claude ran the app beside a separate simple counter on the same live stream for seven minutes, and cut the app's connection on purpose. There were no duplicates, and the reconnect did not raise the count. During the test, a real burst took the app from 1,154 to 2,691 edits a minute, while the separate counter went from 1,183 to 2,727.

**Kept:** the code, unchanged. We could not replay the original jump, but the app followed a bigger one correctly.

**Why:** "fixing" a correct number would have added a bug.

## What I did not use AI for

- **Commits and pushes.** I made every one myself, after each step.
- **Final decisions.** Claude suggested options and I chose. For example, I decided that the AI had to be free to run, which is why the app uses Gemini's free tier.
- **The facts on the dashboard.** Edits per minute, top pages and the first vandalism check are ordinary code. Gemini only adds a summary and a second opinion, so the dashboard still works without it.
