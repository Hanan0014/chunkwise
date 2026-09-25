# 16 · Limits for 11 users

Status: ready-for-agent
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
- [ ] Per-user and global limits enforced
- [ ] Data older than 7 days is removed
- [ ] Notice shown at sign-up and upload
- [ ] Allowance math recorded

## Blocked by
- 12 · Take a quiz
