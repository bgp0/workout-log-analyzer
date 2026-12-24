import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analyzer import Entry, load_entries, personal_records, summarize, weekly_volume  # noqa: E402

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample_workouts.csv"


class AnalyzerTests(unittest.TestCase):
    def test_volume_and_1rm(self):
        entry = Entry(date(2026, 11, 2), "Squat", "Legs", 4, 8, 60)
        self.assertEqual(entry.volume, 1920)
        self.assertAlmostEqual(entry.estimated_1rm, 76.0)

    def test_sample_data_loads_and_summarizes(self):
        entries = load_entries(SAMPLE)
        summary = summarize(entries)
        self.assertGreaterEqual(summary["training_days"], 20)
        self.assertGreater(summary["total_volume_kg"], 0)
        self.assertEqual(
            round(sum(summary["weekly_volume_kg"].values()), 1),
            summary["total_volume_kg"],
        )

    def test_personal_record_picks_best_estimate(self):
        entries = [
            Entry(date(2026, 11, 2), "Bench Press", "Chest", 4, 8, 50),
            Entry(date(2026, 11, 9), "Bench Press", "Chest", 4, 6, 55),
        ]
        record = personal_records(entries)["Bench Press"]
        self.assertEqual(record["weight_kg"], 55)
        self.assertEqual(weekly_volume(entries).keys(), {"2026-W45", "2026-W46"})


if __name__ == "__main__":
    unittest.main()
