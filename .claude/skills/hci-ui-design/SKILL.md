---
name: hci-ui-design
description: Use when designing, restyling or reviewing a user interface (web pages, forms, quizzes, dashboards, mobile screens), when a UI looks plain, cluttered or confusing, or when checking layout on phone, tablet and desktop widths, touch targets, contrast, keyboard use or error messages.
---

# HCI UI design

## Overview
Good UI closes two gaps: users can see **what they can do** (gulf of execution) and can tell **what just happened** (gulf of evaluation). Everything below serves those two, within human limits on attention, memory and movement. Distilled from an HCI course (lectures 01–10 and the usability-heuristics lecture); details and sources in `principles.md`.

## Review a screen in this order
1. **Purpose**: one primary action per screen or card, visually strongest (focal point). Secondary actions quieter.
2. **Visibility and status**: every state shown: loading, empty, error, success, progress, how many left.
3. **Feedback**: every action answers within ~0.1 s (pressed state), a spinner or progress after ~1 s, a message on finish.
4. **Grouping**: related things close and inside one card (proximity, common region); unrelated things separated by space.
5. **Hierarchy**: page title > section > card title > body > meta, by size, weight and colour, not by colour alone.
6. **Recognition over recall**: show options, current choices, and context (which PDF, which level, which page).
7. **Errors**: prevent first (constraints, disabled until valid); messages plain, polite, specific, with the fix.
8. **Consistency**: one button style per role, one spacing scale, one radius, same words for the same thing.
9. **Minimalism**: remove anything that doesn't help the task; cap visible choices (Hick, Miller).
10. **Conviviality and style**: friendly tone, calm palette, attractive but never at the cost of clarity.

## Responsive and accessibility checklist
| Check | Target |
|---|---|
| Widths | 360, 768, 1280 px: no horizontal scroll, one column on phones |
| Touch targets | ≥ 44 × 44 px, ≥ 8 px apart (Fitts) |
| Text | body ≥ 16 px on phones, line length ≤ ~70 characters, line height ~1.5 |
| Contrast | WCAG AA: 4.5:1 body text, 3:1 large text and UI borders |
| Colour | never the only signal: add icon or words (✓/✗, "correct") |
| Keyboard | every control reachable, visible focus ring, logical order |
| Labels | every input has a visible label; icons have text or aria-label |
| Motion | short and purposeful; respect `prefers-reduced-motion` |
| Theme | light and dark via `prefers-color-scheme`, both meeting contrast |

## Common mistakes
- Pretty but mute: no loading or success state, so users click twice.
- Everything the same weight: no focal point, the eye has nowhere to land.
- Grey-on-grey meta text that fails contrast.
- Tiny links as the main action on mobile.
- Error messages that blame ("Invalid!") or say nothing about the fix.
- Hiding the current context (which document, which level) so users must remember it.
