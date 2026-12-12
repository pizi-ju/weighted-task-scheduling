"""暴力枚举 oracle：小规模子集枚举，用来对拍 DP 的正确性。

只适合 n <= 22 左右（2^n 个子集）。实现上刻意不复用 dp.py 的任何逻辑，
保证它是一份「独立答案」，否则对拍就没有意义。
"""

from __future__ import annotations

from typing import Sequence

from scheduler.io import Result, Task

MAX_N = 22


def solve_brute(tasks: Sequence[Task]) -> Result:
    ordered = sorted(tasks, key=lambda t: (t.start, t.end, t.task_id))
    n = len(ordered)
    if n == 0:
        return Result(max_value=0, selected=[])
    if n > MAX_N:
        raise ValueError(f"暴力枚举只支持 n <= {MAX_N}，当前 n = {n}")

    best_value = -1
    best_mask = 0
    for mask in range(1 << n):
        value = 0
        last_end = -1
        feasible = True
        for i in range(n):
            if not mask >> i & 1:
                continue
            task = ordered[i]
            if task.start < last_end:
                feasible = False
                break
            last_end = task.end
            value += task.value
        if feasible and value > best_value:
            best_value = value
            best_mask = mask

    selected = [ordered[i].task_id for i in range(n) if best_mask >> i & 1]
    return Result(max_value=best_value, selected=selected)
