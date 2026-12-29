# CodePilot Benchmark

Reproducible SWE-bench Lite evaluation of three frozen CodePilot submissions. This repository contains final patches, a dataset and configuration lock, and the evaluation code. No inference credentials are required.

| Submission | Tasks | Non-empty patches | Empty patches |
| --- | ---: | ---: | ---: |
| [v2.0](predictions/v2.jsonl) | 300 | 219 | 81 |
| [v3.0](predictions/v3.jsonl) | 300 | 290 | 10 |
| [v4.0](predictions/v4.jsonl) | 300 | 298 | 2 |

## Evaluation protocol

Each version gets one submission per task. All 900 records count toward the denominators, including 93 empty patches that score zero without executing tests. Non-empty predictions run in separate Docker evaluations with the official SWE-bench 5.0.2 harness. These are self-run scores.

The [lock](evaluation.json) fixes the exact dataset revision, SHA-256 checksums, 84 task partitions, 420-second timeout and two workers. Each partition evaluates v2, v3 and v4 on the same Ubuntu 24.04 runner. No earlier grades are imported. A valid verdict is final. Retries are limited to missing evidence. Two confirmed timeouts after applying the same patch score zero and remain explicitly marked. Infrastructure failures block the report.

## Reproduce

Run the [workflow](.github/workflows/evaluate.yml) manually or install Python 3.12, Docker, swebench==5.0.2 and pyarrow on Linux x86-64. Run `python evaluate.py matrix` for the partition list. Use a clean working directory for each `python evaluate.py grade N` invocation and store its evidence directory as inputs/grades-N. Then run `python evaluate.py join inputs` to check coverage and patch hashes and build the report.

Predictions contain changes against upstream open-source projects. Upstream notices and licenses continue to apply. The benchmark dataset and evaluation tooling are maintained by [SWE-bench](https://www.swebench.com/).
