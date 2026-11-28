# math-content-training-app
App to train my kid for Math Competition

## Files

- `src/index.html`: the page shell, with slots for the styles and scripts
- `src/css/`: the styles, one file per area
- `src/js/`: the scripts, one file per area of the app
- `skill_map.json`: the contests, skills, topics, difficulty anchors, style guides and mock test papers
- `math-contest-trainer.html`: the built page that gets published. Generated, never edited by hand.
- `build.py`: assembles the built page from everything above
- `server/`: the local backend for the home computer (Postgres and the Claude agents). See `server/README.md`.
- `docs/roadmap.md`: plans, decisions and what comes next

| Script | What it holds |
|---|---|
| `01-setup.js` | The skill map, constants and small helpers |
| `02-state.js` | Learner state, loading and saving |
| `02a-local-store.js` | Saving to the local server's database when served from the home computer |
| `03-leveling.js` | Level changes and choosing the next skill |
| `03a-daily-tally.js` | Problems answered each day, the week and the streak |
| `03b-points.js` | Reward points |
| `03c-answers.js` | Marking answers: multiple choice or typed |
| `04-figures.js` | Figure checking and drawing |
| `05-problems.js` | Prompts, draft checks, and writing problems |
| `06-practice-flow.js` | Placement, answering, retries, moving on |
| `07-tutor.js` | The tutor chat |
| `07a-celebrate.js` | Celebrations for right answers, level-ups and the day's set |
| `08-view-practice.js` | The practice screen |
| `08a-view-home.js` | The home screen |
| `09-view-progress.js` | The progress screen |
| `09b-view-score.js` | The score screen |
| `10-scratchpad.js` | The scratchpad |
| `11-mock-tests.js` | Timed mock tests |
| `12-parents.js` | The Parents tab |
| `12b-local-server.js` | Sending Claude calls through the local server |
| `13-main.js` | Screen switching and startup |

The scripts are pasted together in file-name order and share one scope, so a file can use anything defined in an earlier file. There are no imports.

## Build

Edit files under `src/` or `skill_map.json`, then rebuild:

```bash
python3 build.py          # write math-contest-trainer.html
python3 build.py --check  # fail if the built page is out of date
```

## Figures

Visual skills list the figure types they may use in `skill_map.json` (`"figures": ["grid", "shape"]`).
The generator returns the figure as data, and the app draws it. Types: `grid`, `shape`, `bars`, `table`, `clock`.
The answer check and the tutor read the same data as text, so the picture on screen is the one that was checked.
