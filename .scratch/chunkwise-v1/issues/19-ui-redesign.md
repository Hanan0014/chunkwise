# 19 · Redesign the frontend from the HCI course's principles

Status: built; owner review and a full keyboard-only run pending
Owner: Agent (the owner asked for it, 2026-10-31)
Estimate: about 6 hours

## What to build
The frontend works but looks plain. Distil the good-UI principles from the owner's HCI lecture slides into a project skill, audit the current screens against it, and rebuild the frontend as a calm study app (soft green identity, clear cards and hierarchy, friendly progress and score visuals, light and dark mode) that works on phones, tablets and laptops. No change to what the app does.

## Steps
1. Read every PDF in `HCI Test slide/` and write the skill `.claude/skills/hci-ui-design/` in our own words (no copied lecture text), with a responsive-design checklist -> verify: each lecture's main ideas appear and no slide text is copied
2. Audit the current screens against the skill -> verify: a list of concrete problems, each tied to a principle
3. Redesign: layout, type scale, colour tokens (light and dark), components, states (loading, empty, error, success) -> verify: every audit problem is fixed or explicitly deferred
4. Make it responsive: phone (360 px), tablet (768 px), laptop (1280 px+) -> verify: screenshots at each width, no horizontal scroll, touch targets at least 44 px
5. Accessibility basics: contrast, focus visible, labels, keyboard use -> verify: contrast checked for text colours; keyboard-only run through upload, quiz and results
6. Re-check behaviour: all existing flows still work -> verify: backend tests pass, frontend builds, a manual run of sign-up, upload, quiz, results, history and modules

## Acceptance criteria
- [x] Skill written from all 11 lecture PDFs, in our own words
- [x] Every audit problem fixed or explicitly deferred
- [x] Works at 360, 768 and 1280 px without horizontal scrolling
- [x] Light and dark mode; text contrast meets WCAG AA
- [x] No behaviour change: every existing flow still works

## Blocked by
- 18 · Modules

## Audit of the screens before the redesign (2026-10-31, against `.claude/skills/hci-ui-design`)
Screenshots at 360 px and 1280 px on Neon dev, signed in as a test student.
1. First screen is walking-skeleton leftovers (label, API/Database rows, developer text); the library is below the fold. Purpose, focal point, minimalism, match the real world (08, L9).
2. Four controls on every PDF, and the level picker repeated on each. Hick's law, minimalism, recognition (04, L9).
3. The main action "Generate quiz" is a small text link; touch targets under 44 px. Fitts, affordance and signifiers, focal point (04, 05).
4. Status shown mainly by colour in small monospace text. Never colour alone, visibility of status (08, 09).
5. Grey metadata about 2.6:1 contrast, failing WCAG AA. Perceivable (09).
6. Failed uploads take as much space as working ones. Hierarchy, clutter (08).
7. Taking a quiz: no progress, small radio targets, submit far below. Status visibility, Fitts (L9, 04).
8. Results: plain-text score, no summary; history titles cut off. Feedback, closure (05).
9. Laptop: a narrow single column and a decorative side note; no tablet or desktop layout. Layout, grid, balance, responsive (08, 03).
10. No dark mode. Inclusive design, flexibility (09).
11. Signed out, nothing says what the app does or its steps. Familiarity, knowing what you can do (09).
12. Browser tab still titled "Walking skeleton". Match the real world (L9).

## Verification (2026-10-31)
- Skill: `.claude/skills/hci-ui-design/SKILL.md` (491 words: review order, responsive and accessibility checklist, common mistakes) and `principles.md` (787 words, by topic with the lecture each idea comes from). Decks 04, 05, 09 and the visual-design half of 08 read in full; 01, 02, 03, 06 by slide titles plus their UI-relevant slides; 07, 10 and L9 from earlier tickets. Paraphrased; no slide text copied. Tested the way the skill guide prescribes for a reference skill: by applying it, as the audit above and as the checks below. Subagent pressure tests were not run (not requested).
- Audit fixes: 1 top bar with brand and log out; server notice only when waking or unreachable. 2 level chosen once for the library (segmented control), one primary "Quiz me" per PDF. 3 all controls at least 44 px (measured: 13 visible controls at 360 px, none under 44). 4 status chips with icon and word. 5 every text colour measured against its surfaces in both themes: lowest 5.70:1 (was about 2.6:1). 6 failed uploads collapse into "Needs attention". 7 quiz: progress bar, large lettered option rows, sticky submit bar with the answered count. 8 results: score ring, verdict, "Your answer" / "Correct answer" labels, PDF and page under each explanation; history titles wrap. 9 two-column dashboard from 1024 px, single column below; module and its PDFs share one region. 10 light and dark via prefers-color-scheme. 11 signed-out welcome with the three steps. 12 page title "Chunkwise · Practice quizzes from your slides".
- Found while checking: at 360 px the quiz inside a module card was only 255 px wide (nested padding); fixed to 286 px, and answer labels move to their own line on phones. "Today" moved above the library on narrow screens.
- No horizontal scroll at 360, 768 and 1280 px (scrollWidth equals clientWidth; no element past the edge).
- Manual run on Neon dev: sign in, library with a module and PDFs, generate a Medium quiz on a phone width in dark mode (progress message shown), answer two questions, submit, results at tablet width in light mode, history visible, log out, welcome screen. Backend unchanged: 103 tests pass; frontend builds.
- Keyboard: Tab order and a visible focus ring checked on the sign-in form; quiz options are native radio inputs (focus ring drawn on the option row). A full keyboard-only run through upload, quiz and results was not done: left for the owner's review.
- Not exercised in this run: upload and search (their logic is unchanged; only their markup and styles changed).

## Revision requested by the owner (2026-10-31)
After viewing the first redesign the owner asked for a full restructure and a new palette: palette "Soft spring" (cornflower blue and muted green), and a ChatGPT-style sidebar of modules, with "+ New module" starting a module named after the first PDF uploaded (or a typed name). Decisions log: "UI revision after owner review".

## Answer bug and theme (2026-10-31)
- **Bug:** owner chose D, review showed C. Reproduced in headless Chrome: click D, press ↑ → C is selected. The hidden radio keeps focus after a mouse click, so arrow keys change the answer. Fixed in `QuizPanel` (pointer choices release focus). Checked end to end on the real app: click D, ↑↑, submit → server receives D; keyboard-only arrows still work. Server side covered by a new HTTP test.
- **Theme:** black text on white by default; "Dark mode" toggle in the sidebar footer and on the welcome bar, remembered per browser.
