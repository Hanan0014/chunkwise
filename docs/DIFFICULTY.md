# Difficulty levels

The student picks Easy, Medium or Hard before generating a quiz. Each rubric below is sent to the
model word for word (`RUBRICS` in `backend/app/quiz/__init__.py`), so this page and the prompt never
disagree. Example questions are written from `10-Evaluation.pdf` (page in brackets).

The levels follow the first steps of Bloom's taxonomy: remember, understand and apply, then analyze
and evaluate.

## Easy: recall and recognize

**Rubric.** The answer is a fact, term, number or definition stated directly in the lecture. The
question uses simple, direct wording. The student only has to remember it, not reason about it. Wrong
options are other terms or values from the same topic, clearly different from the right one.

**Examples**
1. How many items does the System Usability Scale (SUS) questionnaire have? (p79)
   A. 5 · **B. 10** · C. 15 · D. 20
2. What is the main question a cognitive walkthrough asks about a system? (p48)
   **A. Can a new user learn how to do the task by exploring?** · B. How fast can an expert finish
   the task? · C. Which of two designs gets more clicks? · D. How satisfied are users overall?

## Medium: understand and apply

**Rubric.** The student must show they understand an idea by explaining it in other words or using
it in a simple, concrete situation. The right answer is not a sentence copied from the lecture.
Wrong options are common misunderstandings of the same idea.

**Examples**
1. A team tests a paper prototype with five users every week and changes the design after each
   round. Which kind of evaluation is this? (p13)
   **A. Formative** · B. Summative · C. Analytical · D. A/B testing
2. On an odd-numbered SUS item a user picks 4 on the 1-to-5 scale. How many points does that item
   add before the final multiplication? (p81)
   A. 1 · B. 2 · **C. 3** · D. 4

## Hard: analyze and evaluate (master's level)

**Rubric.** The student must analyze a scenario or judge between options: compare methods, weigh
trade-offs, pick the best choice under stated constraints, or decide whether a claim holds. Every
option is plausible, and finding the best one needs reasoning across two or more ideas from the
lecture, not recall of one fact.

**Examples**
1. A start-up has two days, no budget to recruit participants and an early prototype. It wants to
   know whether first-time users can work out the sign-up flow. Which method fits best? (p47, p50)
   A. Lab usability testing with five users · **B. Cognitive walkthrough** · C. A/B test on the live
   site · D. SUS questionnaire after release
2. An A/B test shows version B gets 12% more sign-ups. The product lead asks why users prefer B.
   What is the most useful next step? (p69, p76)
   A. Run the A/B test again with more traffic · **B. Watch users try both versions while thinking
   aloud** · C. Send a SUS questionnaire to all users · D. Use a GOMS model to predict task time

## How the levels differ, side by side

| | Easy | Medium | Hard |
|---|---|---|---|
| Student must | remember | explain or use | compare, judge, choose |
| Question looks like | "What is…", "How many…" | a short, concrete situation | a scenario with constraints or a claim |
| Wrong options are | other terms from the topic | common misunderstandings | all plausible; only reasoning separates them |
