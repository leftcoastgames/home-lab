# draw-coach

Part of the [home-lab](https://github.com/leftcoastgames/home-lab) stack:
a daily drawing coach that pushes the day's assignment to a phone through
the free [ntfy.sh](https://ntfy.sh) REST API at 19:00, then tracks the
streak. The plan is the full [Drawabox](https://drawabox.com) curriculum
(Lesson 0 through 7, with the box, cylinder, wheel, and treasure chest
challenges in their official slots) expanded into one small assignment
per day. One file of stdlib Python plus `requests`, one JSON config
surface, state in a git-ignored `data/` mount - the same shape as the
email-notifier stack.

The lab box never sees this repo's secrets: the ntfy topic (the only
secret) lives in `data/config.json`, which never enters git.

## The daily assignment

Every push carries three parts:

- **Warmup (10-15 min)** - one sheet drawn from every exercise already
  completed; the pool grows as the curriculum advances. Deterministic
  per day, so a re-run shows the same pick.
- **Main** - the day's slice: either lesson pages (2 per day by default)
  or a challenge count (8 boxes, 8 cylinders, 4 chests, 2 wheels).
- **The 50% rule** - a fun-drawing prompt from observation, reference,
  gesture sites, or a poseable 3D model app. Drawabox's own rule: half
  your drawing time is course work, half is drawing you actually enjoy.
  The prompt pool lives in `prompts.json`.

The push links the lesson page (tap to open it), shows the streak, and
reminds you how to mark the day done.

## The schedule

`curriculum.json` is the source of truth; the pacing knobs ride
`data/config.json` (`pages_per_day`, `boxes_per_day`, ...). Homework page
counts follow the official lists (verified 2026-12-26 against the lesson
pages and community critique records); adjust any number and the schedule
re-derives itself on the next start.

At the default pacing, every day:

| unit | days |
|:---|---:|
| Lesson 0: Getting Started (reading) | 1 |
| Lesson 1: Lines, Ellipses and Boxes | 10 |
| 250 Box Challenge (8/day) | 32 |
| Lesson 2: Contour Lines, Texture and Construction | 7 |
| 250 Cylinder Challenge (8/day, 150 + 100 split) | 32 |
| Lesson 3: Plants | 7 |
| Lesson 4: Insects and Arachnids | 3 |
| Lesson 5: Animals | 8 |
| Lesson 6: Everyday Objects | 6 |
| 25 Wheel Challenge (2/day) | 13 |
| 100 Treasure Chest Challenge (4/day, mixed) | 27 |
| Lesson 7: Vehicles | 8 |
| **total** | **154 (~5 months)** |

Two honest notes: `--done` advances the schedule, it does not judge the
work - Drawabox expects revisions, and the community critiques (free on
Reddit and Discord) are part of the curriculum. And 154 days at 8
boxes/day is a floor, not a deadline; a slower pace is a config edit,
not a failure.

## The toolset

- **Pens** - the fineliners you already own (a 0.5 for linework and a
  0.3/0.1 for texture detail covers everything through Lesson 7). All
  course work is ink on the copy paper you have stacked; no erasing,
  no graphite under-laying for assigned work. A felt-tip or brush pen
  helps fill black areas on insects and animals.
- **3D pose reference** (the practice you wanted the tablet for):
  - [JustSketchMe](https://justsketch.me) - browser poseable mannequins,
    free tier is enough, works on the tablet straight from the browser.
  - [PoseMy.Art](https://posemy.art) - browser, free, more prop and
    camera control.
  - [MagicPoser](https://web.magicposer.com) - mobile app with
    multi-figure scenes.
  - Gesture sources: [Line of Action](https://line-of-action.com),
    [Quickposes](https://quickposes.com), the Croquis Cafe on YouTube.
- **Tablet** - worth grabbing once the daily habit has survived a month
  of paper: a small non-display tablet (One by Wacom, Huion H640P, or
  XP-Pen Deco series) is enough for the 50% half; the paper curriculum
  stays pen-on-paper by law. The pose apps ride the browser, so the
  tablet is for drawing, not for tooling around.
- **Reference board** - [PureRef](https://www.pureref.com)
  (name-your-price desktop app) is the official recommendation for the
  treasure chest challenge.

## Files

| file | purpose |
|---|---|
| `bot.py` | the whole program (Python stdlib + `requests`) |
| `curriculum.json` | the drawabox curriculum as data (units, exercises, pages, urls) |
| `prompts.json` | the 50% rule prompt pool + the closers |
| `config.example.json` | template for `data/config.json` |
| `Dockerfile` | `python:3.13-slim` + `tzdata` + `requests`, non-root |
| `compose.yml` | the stack: `./data` mounted for state |
| `data/config.json` | real settings (never committed, `chmod 600`) |
| `data/state.json` | curriculum position, streak, the day log |
| `data/coach.csv` | permanent log of every push, done, and skip |
| `data/coach.log` | text log |

## Deploy

```bash
cd infra/draw-coach
mkdir -p data
cp config.example.json data/config.json   # set ntfy_topic to a long random string!
chmod 600 data/config.json
docker compose up -d --build
```

The container appears in Portainer as `draw-coach`. The stack needs no
`.local` layer (nothing host-specific; the topic rides `data/config.json`),
so the deploy ritual in [docs/runbook.md](../../docs/runbook.md) is just
steps 1, 2, and 3.

## Phone

Install the ntfy app (Play Store / App Store), subscribe to the topic
from `data/config.json`, done. The topic name is the only secret -
treat it like a password. `healthchecks_url` is optional; if set, the
daemon pings it after every successful push, so silence is itself an
alert.

## Command line

```bash
docker compose exec draw-coach python bot.py --status   # progress dashboard
docker compose exec draw-coach python bot.py --done     # mark today complete
docker compose exec draw-coach python bot.py --skip     # logged, streak resets
docker compose exec draw-coach python bot.py --today    # re-push today's assignment
docker compose exec draw-coach python bot.py --test     # one test push
```

`--console` prints the push instead of POSTing it (offline testing), and
`--config PATH` points anywhere for experiments. Flags: `--today`,
`--done`, `--skip`, `--status`, `--test`, `--console`, `--config PATH`.

## State and backups

`data/` is git-ignored (`infra/**/data/`); git backs up intent, the
data mount's restic backups back up state, same as every other stack.
Deleting `state.json` resets the coach to day 1; editing
`state.current_day` jumps the plan.

## License

GPL-3.0-or-later - see the repo's [`LICENSE`](../../LICENSE).
