# 14 · Eval harness

Status: ready-for-human
Owner: You
Estimate: about 8 hours

## What to build
One command runs the pipeline on the golden PDFs and prints a report: retrieval hit rate, valid-question rate, grounded rate, level tag present, tokens used. A full run stays around 60k tokens so two runs fit inside Groq's daily free cap, and unchanged inputs reuse cached model outputs.

## Steps
1. Choose the golden set: 5 PDFs from at least 2 subjects, kept out of git -> verify: a manifest lists names and sizes
2. Reuse the 20 retrieval pairs and extend them to the full set -> verify: the pairs are reviewed
3. Build the runner with a mode that uses the fake adapters and a mode that uses the real ones -> verify: fake mode runs in seconds inside the test suite
4. Cache model outputs keyed by their inputs -> verify: a second run on unchanged inputs uses almost no tokens
5. Print a report and save a timestamped copy -> verify: two runs can be compared
6. Fail when a metric drops below the recorded baseline -> verify: deliberately worsen a prompt and watch it fail

## Acceptance criteria
- [ ] One command runs the eval
- [ ] Full real run is around 60k tokens or less
- [ ] Cached re-run is nearly free
- [ ] Baseline recorded and enforced

## Blocked by
- 11 · Difficulty levels
- 13 · Grounding check
