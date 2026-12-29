"""Offline checks for reproducibility, identity and missing verdicts."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evaluate import (
    GROUPS,
    read_inputs,
    record,
    verify,
    grade,
    timeout_evidence,
    requested,
)
from compare import compare, RESULTS, VERSIONS, verdict


class Reproducibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_inputs()
        cls.row = next(r for r in cls.data["v4"].values() if r["model_patch"])

    def test_population(self):
        self.assertEqual(len(set(sum(GROUPS, []))), 300)
        self.assertEqual(
            [
                sum(bool(r["model_patch"]) for r in self.data[v].values())
                for v in ("v2", "v3", "v4", "v5")
            ],
            [219, 290, 298, 261],
        )

    def test_isolated_release(self):
        with patch.dict("os.environ", {"LITE_VERSION": "v4"}):
            self.assertEqual(list(read_inputs()), ["v4"])
        with patch.dict("os.environ", {"LITE_VERSION": "unknown"}):
            with self.assertRaises(ValueError):
                requested()

    def test_invalid_grades(self):
        for report in (
            dict(resolved=True, status="empty"),
            dict(resolved=False, infra_failure=True),
            dict(resolved=False, status="timeout"),
            dict(resolved=True, patch_successfully_applied=False),
        ):
            with self.assertRaises(ValueError):
                verify(self.row, record(self.row, report))
        item = record(self.row, dict(resolved=False, patch_successfully_applied=True))
        item["patch_sha256"] = "changed"
        with self.assertRaises(ValueError):
            verify(self.row, item)

    def test_missing_evidence_is_not_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.assertIsNone(timeout_evidence(folder, self.row))
            with patch("evaluate.attempt", return_value=folder), patch(
                "evaluate.time.sleep"
            ), patch("builtins.print"):
                missing = grade("v4", 1, self.data, {}, folder)
            self.assertEqual(
                missing, [k for k in GROUPS[1] if self.data["v4"][k]["model_patch"]]
            )

    @unittest.skipUnless(
        (RESULTS / "comparison.json").exists(), "Awaiting archived results"
    )
    def test_archive(self):
        records = {
            v: json.loads((RESULTS / v / "grades.json").read_bytes()) for v in VERSIONS
        }
        statuses, derived = compare(self.data, records)
        empty = {k for k, r in self.data["v5"].items() if not r["model_patch"]}
        self.assertEqual(len(empty), 39)
        self.assertEqual(empty, {k for k, v in statuses["v5"].items() if v == "empty"})
        self.assertEqual(
            derived, json.loads((RESULTS / "comparison.json").read_bytes())
        )
        for v in VERSIONS:
            self.assertEqual(len(statuses[v]), 300)
            for k, r in records[v].items():
                self.assertEqual(
                    verdict(r["report"]) == "resolved", r["report"]["resolved"]
                )


if __name__ == "__main__":
    unittest.main()
