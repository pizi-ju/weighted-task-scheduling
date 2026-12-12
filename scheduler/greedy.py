"""贪心基线：最早结束时间优先（earliest finish first）。

这条策略能最大化「任务个数」，但不能最大化「总收益」，
见 student_data/02_scheduling/greedy_counterexample.tsv。
保留它作为对照组，用来在实验和报告里说明「为什么必须用 DP」。
"""

from __future__ import annotations

from typing import Sequence

from .io import Result, Task


def solve(tasks: Sequence[Task]) -> Result:
    ordered = sorted(tasks, key=lambda t: (t.end, t.start, t.task_id))
    selected: list[str] = []
    total = 0
    last_end: int | None = None
    for task in ordered:
        if last_end is None or task.start >= last_end:
            selected.append(task.task_id)
            total += task.value
            last_end = task.end
    return Result(max_value=total, selected=selected)
