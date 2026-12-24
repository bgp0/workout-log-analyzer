"""Workout log analyzer: reads a CSV training log and reports volume,
personal records and weekly trends. Standard library only."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class Entry:
    day: date
    exercise: str
    muscle: str
    sets: int
    reps: int
    weight_kg: float

    @property
    def volume(self) -> float:
        """Total load moved, in kg (sets x reps x weight)."""
        return self.sets * self.reps * self.weight_kg

    @property
    def estimated_1rm(self) -> float:
        """Epley estimate of one-rep max from the working weight."""
        return self.weight_kg * (1 + self.reps / 30)


def load_entries(path: Path) -> list[Entry]:
    entries: list[Entry] = []
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = {"date", "exercise", "muscle", "sets", "reps", "weight_kg"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError(f"CSV must have columns: {', '.join(sorted(required))}")
        for line, row in enumerate(reader, start=2):
            try:
                entries.append(Entry(
                    day=date.fromisoformat(row["date"].strip()),
                    exercise=row["exercise"].strip(),
                    muscle=row["muscle"].strip(),
                    sets=int(row["sets"]), reps=int(row["reps"]),
                    weight_kg=float(row["weight_kg"]),
                ))
            except (ValueError, AttributeError) as error:
                raise ValueError(f"Bad row on line {line}: {row}") from error
    if not entries:
        raise ValueError("No workout entries found")
    return sorted(entries, key=lambda e: e.day)


def weekly_volume(entries: list[Entry]) -> dict[str, float]:
    weeks: dict[str, float] = defaultdict(float)
    for entry in entries:
        iso = entry.day.isocalendar()
        weeks[f"{iso.year}-W{iso.week:02d}"] += entry.volume
    return dict(sorted(weeks.items()))


def muscle_volume(entries: list[Entry]) -> dict[str, float]:
    totals: dict[str, float] = defaultdict(float)
    for entry in entries:
        totals[entry.muscle] += entry.volume
    return dict(sorted(totals.items(), key=lambda item: -item[1]))


def personal_records(entries: list[Entry]) -> dict[str, dict]:
    records: dict[str, dict] = {}
    for entry in entries:
        current = records.get(entry.exercise)
        if current is None or entry.estimated_1rm > current["estimated_1rm_kg"]:
            records[entry.exercise] = {
                "date": entry.day.isoformat(),
                "weight_kg": entry.weight_kg,
                "reps": entry.reps,
                "estimated_1rm_kg": round(entry.estimated_1rm, 1),
            }
    return dict(sorted(records.items()))


def summarize(entries: list[Entry]) -> dict:
    training_days = sorted({e.day for e in entries})
    return {
        "entries": len(entries),
        "training_days": len(training_days),
        "period": {"from": training_days[0].isoformat(), "to": training_days[-1].isoformat()},
        "total_volume_kg": round(sum(e.volume for e in entries), 1),
        "weekly_volume_kg": {k: round(v, 1) for k, v in weekly_volume(entries).items()},
        "muscle_volume_kg": {k: round(v, 1) for k, v in muscle_volume(entries).items()},
        "personal_records": personal_records(entries),
    }


def render_svg_chart(weekly: dict[str, float], width: int = 880, height: int = 360) -> str:
    """Render weekly volume as a dependency-free SVG bar chart."""
    labels, values = list(weekly), list(weekly.values())
    peak = max(values) or 1
    margin, chart_h = 56, height - 110
    slot = (width - margin * 2) / max(len(values), 1)
    bar_w = min(slot * 0.62, 72)
    bars = []
    for i, (label, value) in enumerate(zip(labels, values)):
        bar_h = chart_h * value / peak
        x = margin + i * slot + (slot - bar_w) / 2
        y = 40 + chart_h - bar_h
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" '
            f'rx="6" fill="#2f9e6e"/>'
            f'<text x="{x + bar_w / 2:.1f}" y="{y - 8:.1f}" text-anchor="middle" '
            f'font-size="12" fill="#334155">{value:,.0f}</text>'
            f'<text x="{x + bar_w / 2:.1f}" y="{height - 42}" text-anchor="middle" '
            f'font-size="12" fill="#64748b">{label}</text>'
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="system-ui, sans-serif">'
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>'
        f'<text x="{margin}" y="26" font-size="17" font-weight="700" fill="#0f172a">'
        f'Weekly training volume (kg)</text>'
        f'<line x1="{margin}" y1="{40 + chart_h}" x2="{width - margin}" '
        f'y2="{40 + chart_h}" stroke="#cbd5e1"/>' + "".join(bars) + "</svg>\n"
    )


def render_markdown(summary: dict) -> str:
    lines = [
        "# Workout summary", "",
        f"- Period: {summary['period']['from']} to {summary['period']['to']}",
        f"- Training days: {summary['training_days']} ({summary['entries']} logged exercises)",
        f"- Total volume: {summary['total_volume_kg']:,.1f} kg", "",
        "## Volume by muscle group", "",
        "| Muscle | Volume (kg) |", "| --- | ---: |",
    ]
    lines += [f"| {m} | {v:,.1f} |" for m, v in summary["muscle_volume_kg"].items()]
    lines += ["", "## Personal records (estimated 1RM, Epley)", "",
              "| Exercise | Best set | Est. 1RM (kg) | Date |", "| --- | --- | ---: | --- |"]
    lines += [
        f"| {name} | {r['weight_kg']:g} kg x {r['reps']} | {r['estimated_1rm_kg']} | {r['date']} |"
        for name, r in summary["personal_records"].items()
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Analyze a CSV workout log.")
    parser.add_argument("csv", nargs="?", default="data/sample_workouts.csv",
                        help="CSV with date,exercise,muscle,sets,reps,weight_kg")
    parser.add_argument("--out-dir", default="output", help="Where to write summary.md, summary.json and weekly_volume.svg")
    parser.add_argument("--json", action="store_true", help="Print the summary as JSON instead of writing files")
    args = parser.parse_args(argv)
    try:
        summary = summarize(load_entries(Path(args.csv)))
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(summary, indent=2))
        return 0
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.md").write_text(render_markdown(summary), encoding="utf-8")
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (out / "weekly_volume.svg").write_text(render_svg_chart(summary["weekly_volume_kg"]), encoding="utf-8")
    print(f"{summary['training_days']} training days, "
          f"{summary['total_volume_kg']:,.1f} kg total volume -> {out}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
