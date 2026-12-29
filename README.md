# CodePilot Benchmark

**SWE-bench Lite · 300 tasks · 12 repositories · 4 frozen submissions**

CodePilot v5.0 resolved **189 of 300 tasks (63.00%)**. This run graded 261 existing patches and counted all 39 empty submissions as unresolved. The public workflow uses the official SWE-bench 5.0.2 Docker harness and requires no model credentials. Results are independently reproduced. No leaderboard ranking is claimed.

[v5 run](https://github.com/zkingestrus/CodePilot-Benchmark/actions/runs/52543188610) · [Frozen v5 commit](https://github.com/zkingestrus/CodePilot-Benchmark/tree/be4fbec6d6f5aa22644295f430ffe208bd44b34f) · [v2–v4 run](https://github.com/zkingestrus/CodePilot-Benchmark/actions/runs/52464373256) · [All tasks](results/tasks.csv) · [Gains and losses](results/comparison.json) · [Summary](results/summary.json)

| Predictions | Resolved | Rate | Non-empty | Empty | Repeated timeout | Evidence |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| [v2.0](predictions/v2.jsonl) | 161 / 300 | 53.67% | 219 | 81 | 0 | [grades](results/v2/grades.json) |
| [v3.0](predictions/v3.jsonl) | 185 / 300 | 61.67% | 290 | 10 | 1 | [grades](results/v3/grades.json) |
| [v4.0](predictions/v4.jsonl) | 203 / 300 | 67.67% | 298 | 2 | 2 | [grades](results/v4/grades.json) |
| [v5.0](predictions/v5.jsonl) | 189 / 300 | 63.00% | 261 | 39 | 2 | [grades](results/v5/grades.json) |

## v5 全量复评

261 份已有补丁进入 Docker 评分，其中 189 题解决，72 题未解决。其余 39 道题以空补丁计零分。每道题只计一次，分母固定为 300。

v5 相比 v4 新解决 23 题，回退 37 题，净变化 -14 题（-4.67 个百分点）。回退题中有 21 题在 v5 没有补丁。本轮只运行 v5。v2 至 v4 沿用此前同一题集、同一评分配置下的公开复评记录。不同批次的运行环境存在波动，分数差异不能单独归因于模型或某项设计。

历史复核中，v3 的 300 道题解决状态全部一致。v2 从 160 题增到 161 题，唯一变化是 `matplotlib__matplotlib-23987`。两次补丁的 SHA-256 相同，原先失败的回归用例 `test_compressed1` 在复评时通过。仅凭测试报告无法断定变化原因。

在 v5 有补丁的 261 道题上，v4 解决了 182 题，v5 解决了 189 题。其余 39 题中，v4 解决了 21 题，v5 全部计零分。这一拆分用于解释总分变化，不能用子集成绩替代全量结果。

在 72 道有补丁但未解决的题目中，57 题仅目标测试失败，4 题仅回归测试失败，8 题两类测试均失败。另有 1 题未能应用补丁（`django__django-11905`），2 题重复测试超时（`psf__requests-2317` 和 `sympy__sympy-11870`）。

## Results by repository

| Repository | Tasks | v2.0 | v3.0 | v4.0 | v5.0 | v5 vs v4 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| django/django | 114 | 73 | 79 | 86 | 85 | -1 |
| sympy/sympy | 77 | 32 | 41 | 48 | 34 | -14 |
| matplotlib/matplotlib | 23 | 14 | 16 | 17 | 17 | 0 |
| scikit-learn/scikit-learn | 23 | 17 | 19 | 15 | 17 | +2 |
| pytest-dev/pytest | 17 | 10 | 9 | 13 | 12 | -1 |
| sphinx-doc/sphinx | 16 | 6 | 9 | 10 | 10 | 0 |
| astropy/astropy | 6 | 3 | 4 | 4 | 5 | +1 |
| psf/requests | 6 | 0 | 0 | 0 | 0 | 0 |
| pylint-dev/pylint | 6 | 3 | 3 | 3 | 5 | +2 |
| pydata/xarray | 5 | 1 | 2 | 2 | 2 | 0 |
| mwaskom/seaborn | 4 | 1 | 2 | 4 | 1 | -3 |
| pallets/flask | 3 | 1 | 1 | 1 | 1 | 0 |

## Evaluation protocol

The [evaluation lock](evaluation.json) fixes the dataset revision, prediction checksums, 84 partitions, two workers per partition and a 420-second test timeout. The SHA-256 of [v5.jsonl](predictions/v5.jsonl) is `f2945e90f66f4a71df2d2615f33f5dfe670d58454ff990c03f0531960f9f4d18`.

Each task has one prediction. Empty submissions score zero. Non-empty patches are tested in Docker on Ubuntu 24.04. A valid verdict is final. Only missing evidence is retried. Two confirmed test timeouts after applying the same patch count as unresolved. Infrastructure failures block publication until the evidence is complete.

In the [CSV](results/tasks.csv), only `resolved` earns a point. `FAIL_TO_PASS` indicates a target test still fails. `PASS_TO_PASS` indicates a regression. Both labels may apply to one task.

## Reproduce

For an offline integrity check, use Python 3.12 in this directory. The commands validate all 1,200 prediction and verdict pairs, compare the summaries and regenerate the CSV.

~~~bash
python -m unittest -v test_evaluation
python compare.py
git diff --exit-code -- results
~~~

For a fresh Docker evaluation, select a release in the [evaluation workflow](.github/workflows/evaluate.yml). The default is `v5`. Select `all` to evaluate every release. Download the `verified` artifact for the selected release or releases. The separate [archive verification workflow](.github/workflows/verify.yml) checks the archived results on pushes to main without running Docker.

Predictions contain changes against upstream open-source projects. Upstream notices and licenses continue to apply. The dataset and evaluation tools are maintained by [SWE-bench](https://www.swebench.com/).
