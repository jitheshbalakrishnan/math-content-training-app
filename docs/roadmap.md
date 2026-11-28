# PuzzlePeak roadmap

Plans and decisions made with the owner (Jay) while building the app. `CLAUDE.md` says how the
code works; this file says where it is going and why. Update it when a decision changes.

Last updated: 2026-11-28.

## Where things stand

- **Live app in Claude**: a Claude artifact published from `math-contest-trainer.html`
  (sample, db and user capabilities). It runs Kangaroo (multiple choice), MOEMS Division M and
  RSM IMC (typed answers), practice with leveling, points and badges, the tutor, and mock tests in
  each contest's format. Republishing is done from a Claude chat on claude.ai, to the same
  artifact so the link and saved progress are kept.
- **Local server on the Mac** (`server/`): FastAPI, Postgres 17, the owner's own Claude key.
  Serves the same page at http://localhost:8000. Marks answers, sets levels, gives points, runs
  mock tests on the server clock and lets practice resume on another device.
- Progress in the Claude copy and on the Mac are separate. There is no sync between them.
- Real Claude calls through the server have not yet been confirmed with real problems for the
  typed contests. The first real MOEMS and IMC practice is the real test of problem quality.

## Decisions made

- **Contests**: Math Kangaroo, MOEMS Division M (grades 6-8), RSM IMC (grade 5 and grade 6
  papers). CREST was dropped and replaced by MOEMS. Ten CREST-only skills were removed:
  Roman numerals, symmetry, constructions, profit and loss, simple interest, letter series,
  coding and decoding, analogies, direction sense and family puzzles.
- **MOEMS paper**: 5 typed problems, 30 minutes, 1 point each.
- **IMC paper**: 14 typed questions, 75 minutes, rising difficulty. Points per question are not
  confirmed, so each counts 1. Change `skill_map.json` if the real values are found.
- **Goal**: the win is his score going up from last year.
- **Answer check** (a second Claude solve) stays optional and off by default.
- **Writer mistakes are the biggest risk.** A second-model reviewer (for example a non-Claude
  model) and per-agent hallucination tracking were discussed and deferred as too expensive for
  now. The weekly reviewer agent below is the chosen first step.
- **Audience**: the owner's son, then close family and friends. No sensitive data is collected.
- **Copyright**: past-paper questions and the purchased Kangaroo book stay out of the repo and out
  of prompts. Past papers may go into the owner's local database only.
- **Name**: PuzzlePeak.

## Open decisions

- **AMC 8**: whether to add it (25 multiple-choice questions, 40 minutes, no calculators). It fits
  the existing multiple-choice flow.
- IMC point values per question.

## Next up: login workflow

Built in three pull requests:

1. **"Who's practicing?" picker** (done): on the Mac copy, each browser remembers its last child;
   with one child the page goes straight in, with none it asks for the first. A grown-up adds a
   child from the picker. Switching reloads the page, and is not offered during a mock test.
   No PIN per child, by the owner's choice; one can be added later.
2. **Sign-in with an emailed passcode** (done), by the owner's choice: no passwords, and no Cloudflare
   Access for now. A grown-up types their email, the server emails a short one-time code, and
   the browser keeps a session cookie. Each allowed email belongs to one family, and a family
   sees only its own children. The Mac itself stays allowed without signing in. Codes go out
   through the owner's Gmail (an app password in `.env`); emails are added with
   `server/scripts/allow_email.py`. Adding emails from the Parents page could come later.
   The sign-in page is a welcome page: the PuzzlePeak name, what it is for, then the two steps,
   with "Send a new code" on the code step.
3. **An introduction page** shown once after sign-in, before the picker.

Later: reach the Mac app away from home with Cloudflare Tunnel. A tunnel forwards visitors to
`localhost`, so before it is turned on, `access.py` must stop trusting loopback requests that
arrive through it (requests carrying Cloudflare's `Cf-Ray` or `Cf-Connecting-IP` headers).

Today's access control (`server/app/access.py`): the Mac itself is always allowed; other devices
need `APP_TOKEN`, set once through `/?token=...`, which stores a cookie.

## Agents

Models live in `server/config/agents.toml`, never in code.

- **writer**, **checker**, **tutor** (live): today the page builds their prompts and the server
  only forwards them to Claude. Plan: move the prompts onto the server, so mock test keys never
  reach the browser and prompts and models can change without republishing the page.
- **coach** (scheduled, weekly): a summary for parents on the Parents page, plus a button to run it
  on demand. Runs on the Mac, scheduled with launchd.
- **reviewer** (scheduled, weekly): re-solves a sample of the week's problems and reads tutor
  chats, to catch wrong answer keys and tutor mistakes.

## Later

- MOEMS season tracking: Contests 1 to 5 with a running total.
- Import past papers and answer keys into the local database.
- Last year's scores as a baseline, to show progress against them.
- A "recently answered" screen: question, answer, level and result (mocked up earlier).
- A verified problem bank, so good problems are reused instead of rewritten.
- Opening to others and cloud hosting: needs Postgres in the cloud, a privacy policy and spending
  caps on Claude usage. Planning only so far.
- Commit `server/uv.lock`.

## Known limits

- In the Claude copy the page writes mock test problems itself, so their keys are in browser
  memory during the test. Moving writer prompts to the server fixes this for the Mac copy.
- Tutor chats are not saved.
- The attempts log in the Claude copy is written but nothing reads it.

## Testing notes

- Page changes are tested in headless Chromium with stand-ins for Claude and storage. That proves
  the flow, not the quality of real problems. Serve the page over http for tests that reload:
  Chromium sometimes drops `localStorage` for `file://` pages across a reload.
- Local mode is tested against a stand-in API that uses the server's real rules and checks request
  bodies against the real Pydantic schemas.
- On the Mac: `uv run pytest`, and with `export TEST_DATABASE_URL=postgresql+psycopg:///math_trainer_test`
  to also run the database tests.
