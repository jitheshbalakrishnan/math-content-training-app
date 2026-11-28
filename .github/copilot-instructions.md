# Review instructions for this repository

PuzzlePeak is a single-page practice app for a grade 5-6 student preparing for Math Kangaroo, MOEMS Division M and RSM IMC. Claude writes problems at run time; the page checks, displays and levels them. A local Python server (`server/`) can serve the same page and does the marking, leveling and points itself. See `CLAUDE.md` for the full project rules.

When reviewing a pull request, check these first:

1. **Built page is current.** If anything under `src/` or `skill_map.json` changed, `math-contest-trainer.html` must change too and match `python3 build.py`. Flag hand edits to the built page.
2. **Answer check is honest.** Every problem shown must come from `makeProblem`. The second solve runs only when `verify` is on (off by default, the owner's decision). Flag any copy or tutor rule that calls an answer checked or verified when `checked` is false, and any change that weakens the check when it is on.
3. **No copied contest material.** Flag text that looks like a published contest problem, including in prompts, examples and `skill_map.json`.
4. **Figures stay data-driven.** Figures must pass `validFigure` and be drawn by `figureEl`. Flag any rendering of model-written SVG or HTML, and any new figure type without validation and a `figText` branch.
5. **No `innerHTML` with generated or typed text.** Generated problems, tutor replies, typed answers and parent-entered topics must be inserted as text.
6. **Tutor rule.** `tutorRules` must keep the rule against revealing the answer before the student has answered.
7. **Bounded Claude calls.** No retry loops, no calls on a timer, and a limit on drafts and call time. In local mode the agent is passed with `withAgent()`, never directly.
8. **Page and server rules match.** These pairs change together: `src/js/03-leveling.js` and `server/app/rules/leveling.py`; `typedMatches` in `src/js/03c-answers.js` and `server/app/rules/answers.py`; `pointsFor` in `src/js/03b-points.js` and `server/app/points.py`. Points never change levels.
9. **Mock tests measure.** No hints, tutor or feedback until a mock test ends, remaining time comes from the stored end time, levels never change, and the server keeps keys hidden until the test is finished or abandoned.
10. **State changes are saved and backward compatible.** New fields in learner state need a default in `newState` and must tolerate older saved documents.
11. **Schema changes.** `server/app/models.py` and the migrations must agree (`server/tests/test_schema.py`). A merged migration is never edited; changes go in a new one.
12. **Leveling logic.** Changes to `applyResult`, `pickNext`, `nextTarget` or `advance` should state the intended behavior. The page has no automated tests; the server rules do (`uv run pytest` in `server/`).
13. **Accessibility and layout.** Controls need labels and visible focus, colors must come from the tokens on `:root` (the page is light only, by choice), and nothing may overflow at 400px width.

Prefer specific, verifiable comments over style suggestions. The page has no build tooling beyond `build.py` and no framework, by design.
