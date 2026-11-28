# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# PuzzlePeak (Math Contest Trainer)

A practice app for a grade 5-6 student preparing for Math Kangaroo, MOEMS Division M and the RSM International Math Contest (IMC). It runs as a single page hosted inside Claude. Claude writes each problem, a second Claude call can check the answer (a setting, off by default), and the app adapts difficulty per skill.

## Files

- `src/index.html`, `src/css/*.css`, `src/js/*.js`: the app. The JavaScript files share one scope and are joined in file-name order, so a file may use anything defined in an earlier one. `src/js` contains the placeholder `__SKILLMAP__`.
- `skill_map.json`: contests, topics, skills, level anchors, the contest style guides and papers, and which figure types each skill may use.
- `build.py`: joins the source files and embeds the skill map to produce the built page.
- `math-contest-trainer.html`: the built page that gets published. Generated, never edited by hand.
- `server/`: the local backend (see below).
- `docs/roadmap.md`: plans, decisions made with the owner, open questions and what comes next. Read it before starting new work.

## Commands

```bash
# The page (from the repo root)
python3 build.py && python3 build.py --check

# The server (from server/); copy .env.example to .env at the repo root first (ANTHROPIC_API_KEY, DATABASE_URL)
uv sync
uv run alembic upgrade head                        # after every pull, in case there is a new migration
uv run uvicorn app.main:app --port 8000            # the app at /, every route at /docs
uv run pytest                                      # rules, schemas and the import; no database needed
uv run pytest tests/test_rules.py::test_two_wrongs_go_down   # one test
TEST_DATABASE_URL=postgresql+psycopg:///math_trainer_test uv run pytest   # also the API and migrations
uv run alembic revision --autogenerate -m "what changed"       # drafts a migration; read it before using it
```

## How the pieces fit

- **One page, two runtimes.** `13-main.js` starts the page. Inside Claude, `env.sample` and `env.db` are the artifact's capabilities, and the page marks, levels and scores answers itself (`02-state.js` saves to the artifact db). Served by the server, `findLocalServer()` sets `env.local`, Claude calls go to `/api/claude`, and `02a-local-store.js` sends each answer to the API: the page shows its own result at once and then takes the server's.
- **Server layers.** `app/main.py` (routes) → `app/service.py` (one function per action, given a session and the clock) → `app/rules/` and `app/points.py` (plain functions, no database). `app/access.py` decides who may call the API.
- **Who is calling.** This Mac (loopback) and a device with the `APP_TOKEN` cookie see every family. Any other device signs in with a code emailed to an address in `family_emails` (`app/sign_in.py`, `app/mail.py`, no passwords) and sees only its own family: the middleware in `app/main.py` answers 404 for another family's `/api/children/{id}/...`. On the page, `12d-sign-in.js` shows sign-in and `12c-child-picker.js` shows "who's practicing?".
- **Shared files.** The server reads `skill_map.json` and serves `math-contest-trainer.html` from the repo root, so a change to either affects both runtimes.
- **Rules that exist twice.** Until the page uses the API everywhere, these pairs must stay the same rule. Change both together:

  | Page | Server |
  |---|---|
  | `src/js/03-leveling.js` (`applyResult`) | `app/rules/leveling.py` |
  | `src/js/03c-answers.js` (`typedMatches`) | `app/rules/answers.py` |
  | `src/js/03b-points.js` (`pointsFor`) | `app/points.py` |
  | `src/js/03a-daily-tally.js` (`streak`, `thisWeek`) | `app/rules/progress.py` |

## Build and publish

1. Edit the files under `src/` or `skill_map.json`.
2. Run `python3 build.py`, then `python3 build.py --check`.
3. Commit the source and the built page together.
4. The live page is a Claude artifact published from `math-contest-trainer.html` with the `sample`, `db` and `user` capabilities. Republish to the same artifact so the link and saved progress are kept. Publishing is done from a Claude chat on claude.ai.

## Rules

- **No copied contest problems.** The style guides were written in our own words. The Kangaroo one came from a purchased, copyrighted problem book; MOEMS and IMC from the owner's description and sample papers that are also copyrighted. Never put those sources, their problems, or close paraphrases of them into this repo or into any prompt. Example problems must be original.
- **The answer check is optional and off by default, by the owner's decision.** When `verify` is on in learner state (Parents tab), `makeProblem` has a second independent call solve each draft and discards it on a mismatch. When it is off, drafts are shown as written, each problem is marked `checked: false`, and the tutor is told the key is unchecked. Never tell the student an answer was checked when it was not. `cleanProblem` always validates the draft's structure.
- **Figures are data, drawn by code.** The generator returns a figure spec (`grid`, `shape`, `bars`, `table`, `clock`). `validFigure` checks it, `figureEl` draws it, and `figText` gives the same data to the answer check and the tutor. Never render model-written SVG or HTML.
- **Two kinds of answer.** Kangaroo is multiple choice: `p.answer` is the right choice's position. MOEMS and IMC are typed: `p.kind` is `'typed'`, `p.answer` is the key as text and `p.accepted` lists the forms that count. Mark with `isRight` (src/js/03c-answers.js). Its `typedMatches` is the same rule as `server/app/rules/answers.py`; change both together.
- **Model and learner text goes in with `textContent`.** The `h()` helper does this. Do not use `innerHTML` for generated or typed text.
- **The tutor must not reveal an answer before the student has tried.** Keep that rule in `tutorRules`.
- **Leveling stays in plain code.** `applyResult` and `pickNext` decide levels and the next skill. Claude is used for writing, checking and tutoring only.
- **Claude calls are bounded.** At most two drafts per problem, a time limit per call, and no retry loops. Calls start from a learner action.
- **Points are a reward only.** `pointsFor` (src/js/03b-points.js) gives the level when right first time, 1 for a fixed retry, 0 otherwise (a guess earns 0). Keep it the same rule as `server/app/points.py`. `repoint` adjusts by the difference, so changing a reason never double-counts. Points never change levels.
- **Mock tests measure, practice teaches.** A mock test gives no hints, tutor or feedback until it ends, takes its remaining time from the stored end time, and never changes skill levels. A test cannot be paused: on the server, if the page has not reported in for more than two minutes the test is abandoned and not scored, and the clock keeps running meanwhile (`app/rules/mock_clock.py`).
- **No secrets in the page.** It runs in the viewer's browser.

## Data

- Learner state is one document at `data/users/<id>/state`, mirrored to `localStorage` as a fallback. It includes topics a parent added (`custom`).
- Each answered problem is appended to `data/users/<id>/log/attempts`. Nothing reads this log yet.
- Tutor chats are not saved.
- A mock test in progress or just finished is one document at `data/users/<id>/mock`, also mirrored to `localStorage`. The last 20 results are kept in learner state as `mocks`.

## Local backend (`server/`)

A Python backend for the owner's Mac: Postgres 17, and later the agents. See `server/README.md`.

- `app/models.py` is the schema; each migration in `migrations/versions/` must match it (`tests/test_schema.py` checks).
- Every row that belongs to a child carries `child_id`. Problems belong to no child; one child never gets the same problem twice.
- Status columns are text with a CHECK constraint, not Postgres enums.
- Each agent's model lives in `config/agents.toml`, never in code.
- The server marks answers, changes levels and gives points (`app/rules/`); it never trusts the page for these.
- Mock test keys stay hidden from the API until the test is finished or abandoned.
- The page can also be served by the server (`GET /`). There, `env.local` is true and `env.sample` is `localSample()` (`src/js/12b-local-server.js`), which sends each call to `/api/claude` with its agent: `writer`, `checker` or `tutor`. Pass the agent through `withAgent()`, never directly, because Claude's own page does not accept the option. The key stays on the server.
- A migration that has been merged is never edited; changes go in a new one.
- Learner data and source papers stay out of the repo: exports, `import.sql` and PDFs are ignored by git. Past-paper questions may go into the owner's local database, never into the repo.
- Secrets come from `.env` at the repo root, never committed.
- Sign-in codes and session tokens are stored only as hashes. Anything that forwards outside requests to `localhost` (a tunnel, a proxy) would make every visitor look like this Mac to `access.py`; fix that before turning one on.

## Skill map conventions

- Skill ids are `topic.name`. Skills added by a parent in the app get `custom.<id>` and live in learner state, not in this file.
- `levels` holds anchors for levels 1, 3 and 5. Levels 2 and 4 are interpolated by the generator.
- `figures` lists the figure types a skill may use. Leave it out for text-only skills.
- A contest entry may carry `short` (display name), `choices` (4 or 5 answer choices), `answer: "typed"` (answered by writing a number, not by choosing), `grades` (a separate paper per grade, picked on the mock test page), `style` (rules, tiers with levels, original examples; a typed contest's examples have `answer_text` instead of choices) and `paper` (minutes, unit, note, sections) for mock tests. A contest without a `paper` borrows Kangaroo's.
- MOEMS replaced the CREST entry, whose key was `olympiad`. The page moves a saved `olympiad` choice to `moems` when it loads.
- `extra: true` marks a skill that is practiced but is not in the contest's own syllabus, so mock tests leave it out.
- To add a contest: add it under `contests`, tag existing skills that overlap, and add new skills for the rest. `build.py` rejects unknown prerequisite ids.

## Testing

The page has no test suite. Page changes are checked in a headless browser with stand-ins for Claude and storage, which proves the flow but not the quality of real generated problems. Say whether a change was tested that way or with real Claude calls. Serve the page over http for tests that reload; Chromium can drop `localStorage` for `file://` pages.

The server has a pytest suite in `server/tests/` (see Commands). Without `TEST_DATABASE_URL` the database tests are skipped; point it at an empty scratch database to also check the API, the migrations and the import against Postgres.

## Working agreement

- One change per branch, with a pull request into `main`. Do not push to `main` directly.
- Keep user-facing copy plain and short. The reader is 10 or 11 years old. Use American spelling (practice, color).
- The page must work at phone width. It uses one light look in every viewer theme, by the owner's choice, with all colors taken from the tokens at the top of the stylesheet.
