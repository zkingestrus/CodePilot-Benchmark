"""Evaluate immutable SWE-bench Lite submissions using the official harness."""

import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parent
LOCK = json.loads((ROOT / "evaluation.json").read_bytes())
VERSIONS = tuple(LOCK["predictions"])
if VERSIONS not in (("v2", "v3", "v4"), ("v2", "v3", "v4", "v5")):
    raise ValueError("Unexpected release set")
GROUPS = LOCK["groups"]


def requested():
    version = os.environ.get("LITE_VERSION", "all")
    if version == "all":
        return VERSIONS
    if version not in VERSIONS:
        raise ValueError("Missing frozen version: " + version)
    return (version,)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, obj):
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(".part")
    tmp.write_text(
        json.dumps(obj, sort_keys=True, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    tmp.replace(path)


def read_inputs():
    ids = sum(GROUPS, [])
    if (
        len(ids) != 300
        or len(set(ids)) != 300
        or any(not re.fullmatch(r"[\w.-]+__[\w.-]+-\d+", i) for i in ids)
    ):
        raise ValueError("Expected 300 unique Lite test IDs")
    data = {}
    for v in requested():
        blob = (ROOT / "predictions" / f"{v}.jsonl").read_bytes()
        if sha(blob) != LOCK["predictions"][v]:
            raise ValueError(f"Changed predictions {v}")
        rows = [json.loads(x) for x in blob.splitlines()]
        by_id = {r["instance_id"]: r for r in rows}
        if len(rows) != 300 or set(by_id) != set(ids):
            raise ValueError("Input population mismatch")
        for row in rows:
            if (
                set(row) != {"instance_id", "model_name_or_path", "model_patch"}
                or row["model_name_or_path"] != f"codepilot-{v}-full"
                or type(row["model_patch"]) != str
            ):
                raise ValueError("Invalid submission")
        data[v] = by_id
    return data


def dataset():
    import pyarrow.parquet as pq
    import pyarrow as pa

    for attempt in range(4):
        try:
            with urllib.request.urlopen(LOCK["dataset_url"], timeout=120) as res:
                blob = res.read()
            if sha(blob) != LOCK["dataset_sha256"]:
                raise ValueError("Dataset digest mismatch")
            rows = pq.read_table(pa.BufferReader(blob)).to_pylist()
            data = {row["instance_id"]: row for row in rows}
            if len(rows) != 300 or set(data) != set(sum(GROUPS, [])):
                raise ValueError("Unexpected dataset")
            return data
        except OSError:
            if attempt == 3:
                raise
            time.sleep(4 * (attempt + 1))


def record(row, report, **extra):
    return dict(
        instance_id=row["instance_id"],
        patch_sha256=sha(row["model_patch"].encode()),
        harness=LOCK["harness"],
        report=report,
        **extra,
    )


def verify(row, entry):
    report = entry["report"]
    if (
        entry["instance_id"] != row["instance_id"]
        or entry["harness"] != LOCK["harness"]
        or entry["patch_sha256"] != sha(row["model_patch"].encode())
        or report.get("infra_failure")
        or type(report.get("resolved")) is not bool
    ):
        raise ValueError("Evidence mismatch")
    status = report.get("status")
    if (not row["model_patch"]) != (status == "empty"):
        raise ValueError("Inconsistent empty status")
    if status == "timeout":
        if (
            entry.get("source") != "timeout_policy"
            or report["timeout_seconds"] != LOCK["timeout_seconds"]
            or len({t["log_sha256"] for t in entry["traces"]}) != 2
        ):
            raise ValueError("Unconfirmed timeout")
    elif (
        status != "empty" and type(report.get("patch_successfully_applied")) is not bool
    ):
        raise ValueError("Missing official patch verdict")
    if report["resolved"] and (
        status in ["empty", "timeout"] or not report["patch_successfully_applied"]
    ):
        raise ValueError("Invalid solved verdict")


def timeout_evidence(folder, row):
    name = row["instance_id"]
    log = folder / "run_instance.log"
    output = folder / "test_output.txt"
    diff = folder / "patch.diff"
    if not all(f.is_file() for f in (log, output, diff)):
        return None
    message = f"Error in evaluation for {name}: Test timed out after {LOCK['timeout_seconds']} seconds."
    text = log.read_bytes()
    raw = output.read_bytes()
    if (
        message.encode() in text
        and b">>>>> Applied Patch:" in text
        and f"Timeout error: {LOCK['timeout_seconds']} seconds exceeded.".encode()
        in raw
        and row["model_patch"].encode() == diff.read_bytes()
    ):
        return dict(message=message, log_sha256=sha(text), output_sha256=sha(raw))
    return None


def attempt(batch, source, base, tag):
    base.mkdir(parents=True)
    label = batch[0]["model_name_or_path"]
    ids = [r["instance_id"] for r in batch]
    for filename, rows in [
        ("subset.jsonl", [source[i] for i in ids]),
        ("submission.jsonl", batch),
    ]:
        (base / filename).write_bytes(
            b"".join((json.dumps(r) + "\n").encode() for r in rows)
        )
    run_id = tag + "-" + sha((base / "submission.jsonl").read_bytes())[:12]
    args = [
        sys.executable,
        "-m",
        "swebench.harness.run_evaluation",
        "--dataset_name",
        "subset.jsonl",
        "--predictions_path",
        "submission.jsonl",
        "--instance_ids",
        *ids,
        "--max_workers",
        str(LOCK["workers"]),
        "--timeout",
        str(LOCK["timeout_seconds"]),
        "--run_id",
        run_id,
    ]
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("GITHUB_", "ACTIONS_", "RUNNER_"))
        and not k.endswith(("_TOKEN", "_KEY", "_SECRET"))
    }
    with (base / "harness.log").open("wb") as log:
        proc = subprocess.run(
            args, cwd=base, env=env, stdout=log, stderr=subprocess.STDOUT
        )
    if proc.returncode:
        print(
            f"{label} harness exit {proc.returncode}, checking per-task reports",
            flush=True,
        )
    return base / "logs" / "run_evaluation" / run_id / label


def grade(v, group, inputs, source, out):
    def dest(n):
        return out / v / (n + ".json")

    def submit(row, result):
        verify(row, result)
        write(dest(row["instance_id"]), result)
        print(
            v,
            row["instance_id"],
            result["report"].get("status", "report"),
            result["report"]["resolved"],
            flush=True,
        )

    pending = []
    for n in GROUPS[group]:
        row = inputs[v][n]
        if dest(n).exists():
            verify(row, json.loads(dest(n).read_bytes()))
        elif row["model_patch"]:
            pending.append(row)
        else:
            submit(row, record(row, dict(status="empty", resolved=False)))
    traces = {r["instance_id"]: [] for r in pending}
    with tempfile.TemporaryDirectory() as tmp:
        for no in range(3):
            if not pending:
                break
            logs = attempt(pending, source, Path(tmp) / str(no), f"{v}-{group}-{no}")
            retry = []
            for row in pending:
                name = row["instance_id"]
                folder = logs / name
                path = folder / "report.json"
                if path.exists():
                    report = json.loads(path.read_bytes())[name]
                    if (
                        not report.get("infra_failure")
                        and type(report.get("resolved")) is bool
                    ):
                        submit(row, record(row, report))
                        continue
                else:
                    trace = timeout_evidence(folder, row)
                    if trace:
                        traces[name].append(trace)
                        if len(traces[name]) == 2:
                            submit(
                                row,
                                record(
                                    row,
                                    dict(
                                        status="timeout",
                                        resolved=False,
                                        timeout_seconds=LOCK["timeout_seconds"],
                                    ),
                                    source="timeout_policy",
                                    traces=traces[name],
                                ),
                            )
                            continue
                retry.append(row)
            pending = retry
            if pending:
                print(
                    "Retrying missing evidence",
                    v,
                    [r["instance_id"] for r in pending],
                    flush=True,
                )
                time.sleep(6)
    return [r["instance_id"] for r in pending]


def aggregate(folder, inputs):
    report = {}
    for v in requested():
        records = {}
        for path in folder.glob(f"grades-*/{v}/*.json"):
            entry = json.loads(path.read_bytes())
            name = entry["instance_id"]
            if name in records or path.stem != name:
                raise ValueError("Duplicate or misnamed grade")
            group = int(path.parents[1].name.split("-")[-1])
            if not 0 <= group < len(GROUPS) or name not in GROUPS[group]:
                raise ValueError("Wrong partition")
            verify(inputs[v][name], entry)
            records[name] = entry
        if set(records) != set(inputs[v]):
            raise ValueError(f"{v} only {len(records)} records")
        write(ROOT / "results" / v / "grades.json", records)
        report[v] = dict(
            total=len(records),
            resolved=sum(x["report"]["resolved"] for x in records.values()),
            empty=sum(x["report"].get("status") == "empty" for x in records.values()),
            timeout=sum(
                x["report"].get("status") == "timeout" for x in records.values()
            ),
        )
    write(ROOT / "results" / "summary.json", report)
    print(json.dumps(report, indent=2))


def main():
    command = sys.argv[1]
    data = read_inputs()
    if command == "matrix":
        print(json.dumps(list(range(len(GROUPS))), separators=(",", ":")))
    elif command == "join":
        aggregate(Path(sys.argv[2]), data)
    elif command == "grade":
        if importlib.metadata.version("swebench") != LOCK["harness"]:
            raise RuntimeError("Harness drift")
        group = int(sys.argv[2])
        if not 0 <= group < len(GROUPS):
            raise ValueError("Invalid group")
        source = dataset()
        missing = []
        for v in requested():
            missing.extend(grade(v, group, data, source, Path("evidence")))
        if missing:
            raise RuntimeError("Missing evidence: " + str(missing))
    else:
        raise ValueError("Expected matrix, grade or join")


if __name__ == "__main__":
    main()
