"""Recompute comparisons from the complete set of hash-checked public verdicts."""

import csv
import json
from collections import Counter, defaultdict
from itertools import combinations
from evaluate import read_inputs, verify, write, ROOT, VERSIONS

RESULTS = ROOT / "results"


def verdict(report):
    if report["resolved"]:
        return "resolved"
    if report.get("status") in ("empty", "timeout"):
        return report["status"]
    if not report.get("patch_successfully_applied"):
        return "apply_failed"
    failed = [
        k
        for k in ("FAIL_TO_PASS", "PASS_TO_PASS")
        if report.get("tests_status", {}).get(k, {}).get("failure")
    ]
    return "+".join(failed) or "unresolved"


def repo(name):
    return name.rsplit("-", 1)[0].replace("__", "/", 1)


def compare(data, grades):
    results = {}
    solved = {}
    repos = defaultdict(Counter)
    for v in VERSIONS:
        if set(data[v]) != set(grades[v]):
            raise ValueError(f"Incomplete {v} evidence")
        statuses = {}
        for name, entry in grades[v].items():
            verify(data[v][name], entry)
            statuses[name] = verdict(entry["report"])
            repos[repo(name)][v] += int(statuses[name] == "resolved")
        results[v] = statuses
        solved[v] = {n for n, s in statuses.items() if s == "resolved"}
    transitions = {}
    for a, b in combinations(VERSIONS, 2):
        transitions[f"{a}_to_{b}"] = dict(
            gained=sorted(solved[b] - solved[a]),
            lost=sorted(solved[a] - solved[b]),
            both=len(solved[a] & solved[b]),
            neither=len(results[a]) - len(solved[a] | solved[b]),
        )
    for n in results["v2"]:
        repos[repo(n)]["total"] += 1
    return results, dict(
        transitions=transitions,
        by_repo=repos,
        outcomes={v: Counter(results[v].values()) for v in VERSIONS},
    )


def main():
    data = read_inputs()
    grades = {
        v: json.loads((RESULTS / v / "grades.json").read_bytes()) for v in VERSIONS
    }
    statuses, report = compare(data, grades)
    summary = json.loads((RESULTS / "summary.json").read_bytes())
    for v in VERSIONS:
        if summary[v] != {
            "total": 300,
            **{
                key: report["outcomes"][v][key]
                for key in ("resolved", "empty", "timeout")
            },
        }:
            raise ValueError(f"Summary mismatch for {v}")
    write(RESULTS / "comparison.json", report)
    with (RESULTS / "tasks.csv").open("w", encoding="utf8", newline="") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(["instance_id", "repo", *VERSIONS])
        for name in sorted(data["v2"]):
            out.writerow([name, repo(name), *(statuses[v][name] for v in VERSIONS)])
    print(json.dumps(summary, indent=2))
    for pair, t in report["transitions"].items():
        print(pair, len(t["gained"]), "gains,", len(t["lost"]), "losses")


if __name__ == "__main__":
    main()
