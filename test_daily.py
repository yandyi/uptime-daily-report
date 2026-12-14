import unittest
from dataclasses import replace
from pathlib import Path

from daily import daily, read_log


class DailyTest(unittest.TestCase):
    data = read_log(Path(__file__).with_name("sample.csv"))

    def test_midnight(self):
        rows = daily(reversed(self.data), 50)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["date"], "2026-01-02")
        self.assertFalse(rows[0]["below_target"])
        self.assertEqual(rows[0]["p95_ms"], 85)

    def test_failure(self):
        item = self.data[1]
        row = daily([item, replace(item, timestamp="2026-01-01T15:59:30Z")])[0]
        self.assertEqual(row["longest_failure_run"], 2)
        self.assertIsNone(row["p95_ms"])

    def test_percentile(self):
        samples = [replace(self.data[0], latency_ms=i) for i in range(1, 21)]
        self.assertEqual(daily(samples)[0]["p95_ms"], 19)
