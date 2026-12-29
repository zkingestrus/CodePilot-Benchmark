# CodePilot Benchmark

**SWE-bench Lite · 300 tasks × 3 frozen submissions · 12 repositories**

CodePilot v4.0 resolved **203 of 300 tasks (67.67%)**. It solved 29 tasks missed by v3.0 and lost 11 previously solved tasks, gaining 18 overall. The evaluation used the official SWE-bench 5.0.2 harness on GitHub-hosted Ubuntu runners. These are independently reproduced results, with no leaderboard ranking claimed.

[Evaluation run](https://github.com/zkingestrus/CodePilot-Benchmark/actions/runs/52464373256) · [All 300 tasks](results/tasks.csv) · [Gains and losses](results/comparison.json) · [Summary](results/summary.json) · [Frozen evaluation commit](https://github.com/zkingestrus/CodePilot-Benchmark/tree/33c5a1afacd3f3573a5864d7bf3972dfecd1db04)

| Predictions | Resolved | Rate | Non-empty | Empty | Repeated timeout | Evidence |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| [v2.0](predictions/v2.jsonl) | 161 / 300 | 53.67% | 219 | 81 | 0 | [v2 grades](results/v2/grades.json) |
| [v3.0](predictions/v3.jsonl) | 185 / 300 | 61.67% | 290 | 10 | 1 | [v3 grades](results/v3/grades.json) |
| [v4.0](predictions/v4.jsonl) | **203 / 300** | **67.67%** | 298 | 2 | 2 | [v4 grades](results/v4/grades.json) |

## 三个版本的复评结果

三版使用相同的 300 个任务、基础提交与评分配置。共核验 900 条记录，807 份非空补丁进入 Docker 评分，93 道空补丁计零分。v4 比 v3 净增 18 题，解决率提高 6 个百分点。Django 和 SymPy 各净增 7 题，scikit-learn 减少 4 题。逐题变化见 [CSV 对照表](results/tasks.csv)。

历史复核中，v3 的 300 道题解决状态全部一致。v2 从 160 题增到 161 题，唯一变化是 `matplotlib__matplotlib-23987`。两次补丁的 SHA-256 相同，原先失败的回归用例 `test_compressed1` 本次通过。仅凭测试报告无法断定变化原因。

## Results by repository

| Repository | Tasks | v2.0 | v3.0 | v4.0 | v4 vs v3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| django/django | 114 | 73 | 79 | 86 | +7 |
| sympy/sympy | 77 | 32 | 41 | 48 | +7 |
| matplotlib/matplotlib | 23 | 14 | 16 | 17 | +1 |
| scikit-learn/scikit-learn | 23 | 17 | 19 | 15 | -4 |
| pytest-dev/pytest | 17 | 10 | 9 | 13 | +4 |
| sphinx-doc/sphinx | 16 | 6 | 9 | 10 | +1 |
| astropy/astropy | 6 | 3 | 4 | 4 | 0 |
| psf/requests | 6 | 0 | 0 | 0 | 0 |
| pylint-dev/pylint | 6 | 3 | 3 | 3 | 0 |
| pydata/xarray | 5 | 1 | 2 | 2 | 0 |
| mwaskom/seaborn | 4 | 1 | 2 | 4 | +2 |
| pallets/flask | 3 | 1 | 1 | 1 | 0 |

## Interpreting the evidence

The project used 804 ordinary harness verdicts and three confirmed timeout outcomes in addition to the 93 empty patches. Both v3 and v4 timed out twice on `sympy__sympy-11870`. The other repeated timeout was `sympy__sympy-19254` in v4. These remain unresolved. A test timeout is recorded separately from an ordinary failed test.

The CSV labels `FAIL_TO_PASS` and `PASS_TO_PASS` identify failures in the target tests and in pre-existing regression tests respectively. The same task can fail both groups. Only `resolved` scores one point. The original patches are fixed, so rerunning the benchmark requires no model credentials.

## Evaluation protocol

Each version gets one submission per task. All 900 records count toward the denominators, including 93 empty patches that score zero without executing tests. Non-empty predictions run in separate Docker evaluations with the official SWE-bench 5.0.2 harness.

The [lock](evaluation.json) fixes the exact dataset revision, SHA-256 checksums, 84 task partitions, 420-second timeout and two workers. Each partition evaluates v2, v3 and v4 on the same Ubuntu 24.04 runner. No earlier grades are imported. A valid verdict is final. Retries are limited to missing evidence. Two confirmed timeouts after applying the same patch score zero and remain explicitly marked. Infrastructure failures block the report.

## Reproduce

For an offline integrity check, run `python compare.py` and `python -m unittest -v test_evaluation` with Python 3.12. This verifies all submitted patch hashes, task IDs, denominators and verdicts, and regenerates the CSV and version comparisons.

Run the [workflow](.github/workflows/evaluate.yml) manually or install Python 3.12, Docker, swebench==5.0.2 and pyarrow on Linux x86-64. Run `python evaluate.py matrix` for the partition list. Use a clean working directory for each `python evaluate.py grade N` invocation and store its evidence directory as inputs/grades-N. Then run `python evaluate.py join inputs` to check coverage and patch hashes and build the report.

Predictions contain changes against upstream open-source projects. Upstream notices and licenses continue to apply. The benchmark dataset and evaluation tooling are maintained by [SWE-bench](https://www.swebench.com/).
