# HCI principles for UI work: reference

Paraphrased from an HCI course's lectures (no lecture text is copied). Numbers in brackets
name the lecture: 01 Introduction, 02 Paradigms, 03 Interaction technologies, 04 Human factors,
05 Interaction design principles, 06 User-centred design, 07 PACT and task analysis,
08 Prototyping and visual design, 09 Usability, accessibility and universal design,
10 Evaluation, L9 Usability heuristics.

## 1. Who, what, where (PACT) [07, 06]
Design for the People, their Activities, the Contexts they work in and the Technologies they
use. Here: students revising, often on a phone between classes, sometimes on a laptop for long
sessions; tasks are upload, wait, quiz, review mistakes. Novices need guidance; repeat users
need speed. Personas and scenarios keep decisions anchored to real users [06].

## 2. The interaction loop [04, 05]
People perceive, think, then act, and look for feedback before the next step. Two gaps break
the loop: not knowing what is possible (execution) and not knowing what happened (evaluation).
Align three models: how the system works, how the designer presents it, and how the user
believes it works. Familiar metaphors and conventions shrink the gap.

## 3. Core design principles [05, 09]
- **Visibility**: available actions and current state can be seen without hunting.
- **Feedback**: fast, consistent responses to every action (visual first; sound and vibration
  only as extras).
- **Constraints**: make wrong actions impossible or harder (disabled buttons, step order).
- **Mapping**: controls sit near and look like what they affect.
- **Consistency**: same look, same behaviour, same words; consistent with platform conventions.
- **Affordances and signifiers**: buttons look pressable, links look like links; icons and
  labels signal what to do.
- **Familiarity**: users' own words, not system terms.
- **Navigation**: users know where they are, what they can do, where they are going and where
  they have been.
- **Control, recovery, flexibility**: users feel in charge, can undo or go back, and both
  novices and experts have a path.
- **Style and conviviality**: attractive, polite and friendly; no abrupt or aggressive messages.

## 4. Rule sets [05, L9]
- **Nielsen's 10 heuristics**: system status visible; match the real world; user control and
  freedom; consistency and standards; error prevention; recognition rather than recall;
  flexibility and efficiency; aesthetic and minimalist design; help users recognise, diagnose
  and recover from errors; help and documentation.
- **Shneiderman's 8 golden rules**: consistency; shortcuts for frequent users; informative
  feedback; dialogues that close (clear end of a task); simple error handling; easy reversal;
  users in control; low short-term memory load.

## 5. Human limits and UX laws [04]
- **Attention** is limited: one focal point, visual hierarchy, highlight what matters.
- **Memory** is limited (Miller, about 7 ± 2): chunk information, prefer recognition.
- **Cognitive load**: split long tasks into steps; remove clutter.
- **Fitts**: big, near targets are faster; key actions within thumb reach on phones.
- **Hick**: more choices, slower decisions; group options, reveal progressively.
- **Jakob**: people expect your app to work like the ones they already use.
- **Proximity**: closeness implies relation.
- **Errors**: slips (wrong action) are fixed by layout and spacing; mistakes (wrong plan) by
  clearer models. Messages: plain words, no blame, no shouting capitals, say how to fix.

## 6. Visual design [08]
- **Layout**: alignment, proximity, balance, white space, consistency; a grid keeps order and
  eases responsive layouts.
- **Typography**: readable sans-serif for UI, few families, size steps for hierarchy, strong
  contrast, generous line height.
- **Colour**: small palette, consistent meaning (green success, red error), contrast, never
  colour alone; use colour to direct attention.
- **Gestalt**: proximity, similarity, common region (cards), figure/ground (dialogs over a dim
  background), continuity (step flows), focal point (primary button), past experience (familiar
  icons).
- **Micro-interactions** [05]: trigger, rules, feedback, loops: small animations confirming an
  action (pressed, selected, saved).

## 7. Devices and input [03, 04]
Touch is direct but imprecise: large, well-spaced targets; visible touch feedback; tolerant of
mistakes. Small screens need simplicity and one column. Web interfaces must adapt to any
device. Adaptive interfaces can personalise, at a privacy cost.

## 8. Accessibility and universal design [09]
- **WCAG POUR**: perceivable (text alternatives, contrast, resizable text), operable (keyboard,
  enough time, no seizure risks), understandable (readable, predictable, input help), robust
  (works with assistive technology). Aim for level AA.
- **Universal design**: equitable use, flexibility, simple and intuitive, perceptible
  information, tolerance for error, low physical effort, size and space for use.
- Inclusive design accepts that one solution rarely fits all; offer choices (e.g. light/dark).

## 9. Evaluate, then iterate [06, 08, 10]
Prototype cheaply, test with real users, iterate. Inspection methods (heuristic evaluation,
cognitive walkthrough) catch many problems fast; usability testing with a few users finds the
real ones; SUS gives a quick satisfaction score.
