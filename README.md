# workout-log-analyzer

A Python data-analysis tool that turns a CSV training log into a readable progress report: total and weekly training volume, volume by muscle group, and personal records with estimated one-rep maxes. Standard library only — no pandas, no matplotlib, nothing to install. The chart is generated as a hand-built SVG, so the whole pipeline runs anywhere Python 3.10+ does.

![Weekly training volume chart](output/weekly_volume.svg)

## Features

- **CSV in, report out** — reads `date,exercise,muscle,sets,reps,weight_kg` rows and writes `summary.md`, `summary.json` and `weekly_volume.svg`
- **Training volume** — sets × reps × weight (kg), totalled overall, per ISO week and per muscle group
- **Personal records** — best set per exercise ranked by Epley estimated 1RM (`weight × (1 + reps/30)`)
- **Dependency-free SVG chart** — weekly volume bar chart generated as text, viewable in any browser and embeddable in Markdown (as above)
- **Sample dataset included** — a fictional 6-week, 4-day-per-week programme (72 logged exercises, 24 training days) so it runs end-to-end out of the box
- **Validated input** — missing columns and malformed rows fail with the offending line number instead of a traceback
- **`--json` mode** — print the summary to stdout for piping into other tools

## Getting started

```bash
git clone https://github.com/bgp0/workout-log-analyzer.git
cd workout-log-analyzer
python3 analyzer.py            # analyzes data/sample_workouts.csv
```

## Usage

```bash
python3 analyzer.py                          # sample data -> output/
python3 analyzer.py my_log.csv               # your own CSV
python3 analyzer.py my_log.csv --out-dir reports
python3 analyzer.py --json                   # summary JSON to stdout
python3 analyzer.py --help
```

Real output on the bundled sample data:

```text
$ python3 analyzer.py
24 training days, 116,712.0 kg total volume -> output/
```

Excerpt from the generated `output/summary.md`:

| Muscle | Volume (kg) |
| --- | ---: |
| Legs | 45,795.0 |
| Back | 36,150.0 |
| Chest | 22,815.0 |
| Arms | 7,992.0 |
| Shoulders | 3,960.0 |

| Exercise | Best set | Est. 1RM (kg) | Date |
| --- | --- | ---: | --- |
| Deadlift | 102.5 kg x 6 | 123.0 | 2026-12-10 |
| Squat | 72.5 kg x 8 | 91.8 | 2026-12-07 |
| Bench Press | 62.5 kg x 8 | 79.2 | 2026-12-08 |

## Input format

```csv
date,exercise,muscle,sets,reps,weight_kg
2026-11-02,Squat,Legs,4,8,60
2026-11-02,Romanian Deadlift,Legs,3,10,50
2026-11-03,Bench Press,Chest,4,8,50
```

One row per exercise per session. Dates are ISO `YYYY-MM-DD`; bodyweight work can be logged with `weight_kg` as added load (or `0`, which contributes no volume but still counts as a training day).

## How it works

`analyzer.py` is organised as small pure functions over a frozen `Entry` dataclass — `load_entries`, `weekly_volume`, `muscle_volume`, `personal_records`, `summarize` — with rendering (`render_markdown`, `render_svg_chart`) kept separate from analysis. Weekly buckets use ISO calendar weeks so a week that spans New Year is still one bucket.

## Project structure

```text
workout-log-analyzer/
├── analyzer.py                 # CLI + analysis + Markdown/SVG rendering
├── data/sample_workouts.csv    # fictional 6-week sample log
├── output/
│   ├── summary.md              # generated report
│   ├── summary.json            # generated machine-readable summary
│   └── weekly_volume.svg       # generated chart
├── tests/test_analyzer.py      # unittest suite (3 tests)
└── README.md
```

## Tests

```bash
python3 -m unittest discover -s tests -v
# Ran 3 tests in 0.001s — OK
```

The tests cover volume/1RM maths, that weekly volumes sum back to the total on the sample data, and personal-record selection.

## Roadmap

- [ ] Per-exercise progression charts
- [ ] Plateau detection (no PR in N weeks)
- [ ] Optional HTML report

## Notes

The sample dataset is fictional and generated for demonstration. Estimated 1RM is an approximation, not a tested max.

## License

[MIT](LICENSE)
