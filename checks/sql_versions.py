"""Offline endpoint and evidence regression checks. No live MySQL connections."""

import json
import subprocess
import sys
import unittest

from tools.sql_versions import BASE, OUT, ROOT, TARGET, lines
from tools.sql_versions.build import render
from tools.sql_versions.cases import COMMON, NEW
from tools.sql_versions.probes import check


def cli(*args):
    out = subprocess.check_output(
        [sys.executable, "-B", str(ROOT / "lookup.py"), "versions", *args], cwd=ROOT
    )
    return json.loads(out)


class VersionChecks(unittest.TestCase):
    def test_offline_rebuild(self):
        for name, content in render(OUT / "evidence").items():
            self.assertEqual((OUT / name).read_text(encoding="utf8"), content, name)

    def test_endpoint_filter(self):
        a = cli("--version", BASE)
        b = cli("--version", TARGET)
        self.assertFalse(any(e["label"] == NEW for e in a["items"]))
        self.assertEqual(len({e["id"] for e in b["items"]}), b["count"])
        self.assertFalse(cli("--version", BASE, "--kind", "statement", "EXCEPT")["items"])
        self.assertEqual(cli("--kind", "statement", "--new", "--module", "DQL")["count"], 2)
        self.assertEqual(cli("--version", BASE, "--kind", "function")["count"], 386)
        self.assertEqual(cli("--kind", "function")["count"], 393)
        bad = subprocess.run(
            [sys.executable, "-B", "lookup.py", "versions", "--version", "8.0.30"],
            check=False,
            capture_output=True,
            cwd=ROOT,
        )
        self.assertEqual(bad.returncode, 2)

    def test_topic_links(self):
        rows = lines(OUT / "8.0.45.jsonl")
        ids = {c for r in rows for c in r.get("simple_cases", [])}
        self.assertEqual(len(ids), 246)
        self.assertNotIn("reg-rare-engine", ids)
        self.assertTrue(
            all(
                r.get("simple_cases") or r["probes"]
                for r in rows
                if r["kind"] == "statement" and r["module"] in ("DDL", "DML", "DQL")
            )
        )
        self.assertIn("week", cli("--kind", "function", "WEEK", "--full")["items"][0]["simple_cases"])

    def test_factor_coverage(self):
        cases = {c["id"]: c for c in lines(OUT / "cases.jsonl")}
        factors = cli("--new", "--kind", "factor")["items"]
        self.assertEqual(len(factors), 30)
        self.assertEqual(cli("--changed", "--kind", "factor")["count"], 10)
        self.assertEqual(
            {k for r in factors for k in r["probes"]}, {k for k, c in cases.items() if c["label"] == NEW}
        )
        self.assertEqual(
            {c["id"] for c in cases.values() if c["label"] != COMMON},
            {l["case_id"] for f in lines(OUT / "factors.jsonl") for l in f["levels"] if "case_id" in l},
        )
        levels = [l["level_id"] for f in lines(OUT / "factors.jsonl") for l in f["levels"]]
        self.assertEqual(len(levels), len(set(levels)))
        self.assertEqual(len(levels), 101)
        for e in lines(OUT / (BASE + ".jsonl")):
            self.assertFalse(any(cases[i]["label"] == NEW for i in e["probes"]))
        self.assertEqual(cli("--new", "--kind", "case", "--search", "TOTAL_ROW_VERSIONS")["count"], 5)

    def test_renames_plugins_and_negatives(self):
        self.assertEqual(cli("--kind", "collation", "--changed")["count"], 28)
        self.assertEqual(cli("--kind", "collation", "--new")["count"], 14)
        self.assertEqual(cli("--kind", "loadable", "--new")["count"], 11)
        r = cli("--kind", "loadable", "GROUP_REPLICATION_GET_WRITE_CONCURRENCY", "--full")["items"][0]
        self.assertEqual((r["environment"], r["label"], r["prepare"]["errno"]), ("plugin", COMMON, 1123))
        r = cli("--kind", "case", "pair.keyring", "--full")["items"][0]
        self.assertEqual(r["steps"][-2]["expect"], {BASE: 1064, TARGET: 4035})
        self.assertTrue(check(None, None))
        self.assertFalse(check(0, None))
        self.assertFalse(check([[1]], {"errno": 0, "rows": [[1], [1]]}))
        self.assertFalse(
            check({"diagnostics": [["Warning", 1048]]}, {"errno": 0, "diagnostics": [["Error", 1048]]})
        )

    def test_denominators(self):
        data = cli("--summary")
        d = data["deep"]
        self.assertEqual(d["levels"], d["bound_levels"] + len(d["supplements"]))
        self.assertEqual((d["levels"], d["bound_levels"]), (2150, 2146))
        self.assertEqual(data["breadth"]["citation"]["behavior"], 669)
        self.assertEqual(data["breadth"]["branches"], 1646)
        self.assertEqual(d["states"][TARGET]["mismatch"] - d["states"][BASE]["mismatch"], 37)
        self.assertEqual(data["simple"][TARGET]["differences"], ["reg-rare-engine"])


if __name__ == "__main__":
    unittest.main()
