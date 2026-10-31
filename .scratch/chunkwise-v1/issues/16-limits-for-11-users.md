# 16 · Limits for 11 users

Status: complete
Owner: Agent
Estimate: about 4 hours

## What to build
Protect the free tiers and the small database: a daily quiz allowance per student (derived from measured tokens per quiz), a global daily cap that shows a friendly 'come back tomorrow', automatic deletion of chunks and quizzes after 7 days, and a notice that PDFs are processed by a third-party free-tier model.

## Steps
1. Compute the allowance from measured tokens per quiz and the daily free cap -> verify: the numbers and the math are in the decisions log
2. Write tests through the limits interface: allowed, over the user limit, over the global cap, new day resets -> verify: the tests fail first
3. Implement counters in Postgres -> verify: all green
4. Show remaining quizzes and friendly messages in the UI -> verify: a manual run shows both messages
5. Delete data older than 7 days whenever the API starts and on a timer while it is awake -> verify: back-dated test data is removed and recent data is kept
6. Add the third-party processing notice at sign-up and upload -> verify: the notice is visible in both places

## Acceptance criteria
- [x] Per-user and global limits enforced
- [x] Data older than 7 days is removed
- [x] Notice shown at sign-up and upload
- [x] Allowance math recorded

## Blocked by
- 12 · Take a quiz

## Verification (2026-10-31)
- Allowance math: decisions log ("Limits"). Groq headers read on 2026-10-31: 1,000 requests a day, 8,000 tokens a minute; 200k tokens a day from the plan. 3 quizzes per student per UTC day; new quizzes stop for everyone once today's quizzes used 160k tokens.
- Tests written first (6 failed before the code), through the limits interface: allowed, 4th quiz refused, class token cap refuses a fresh student, a new day resets, the day starts at midnight UTC, documents older than 7 days are purged with pages, chunks, quizzes, questions and attempts while a 6-day-old one is kept. Over HTTP: the allowance counts down, the 4th quiz gets 429 with "Come back tomorrow", logged out gets 401, and starting the API purges an expired document. The test database now honours ON DELETE CASCADE like Postgres. 95 tests pass.
- Manual run on Neon dev with temporary rows (deleted afterwards): a document back-dated 8 days was gone after the API started; with 3 quizzes today the library showed "Quizzes left today: 0 of 3" and Generate quiz showed the student message; with a 160k-token quiz today the library showed the class message; the notice is visible above Upload a PDF and on the sign-up form.
- Known gap: a failed generation spends tokens but is not counted (only stored quizzes record tokens); accepted because failures are rare.
- No migration: counts come from existing tables.
