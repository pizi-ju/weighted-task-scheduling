"""带收益区间调度（weighted interval scheduling）的动态规划精确解。

记任务按结束时间升序为 T[1..n]，p(j) 为「结束时间 <= T[j].start 的最后一个任务下标」，
dp[j] 为前 j 个任务的最优总收益：

    dp[0] = 0
    dp[j] = max(dp[j-1], dp[p(j)] + value[j])

复杂度：排序 O(n log n)，p(j) 全部由二分求得，共 O(n log n)；DP 与还原 O(n)。
空间：O(n)（p 数组、dp 数组、parent 指针）。
"""

from __future__ import annotations

from bisect import bisect_right
from typing import Sequence

from .io import Result, Task


def sort_tasks(tasks: Sequence[Task]) -> list[Task]:
    """按结束时间升序排列；同时刻结束按 start、task_id 排，保证结果可复现。"""
    return sorted(tasks, key=lambda t: (t.end, t.start, t.task_id))


def predecessors(ordered: Sequence[Task]) -> list[int]:
    """p[j]（1-based）= 与 T[j] 兼容的最后一个任务下标，0 表示不存在。

    因为 ordered 已按 end 升序，ends 单调不减，可直接二分；限制二分范围在 [0, j-1)
    以保证「前一个任务」严格在 j 之前。
    """
    ends = [task.end for task in ordered]
    n = len(ordered)
    p = [0] * (n + 1)
    for j in range(1, n + 1):
        # 在 ordered[0..j-2] 中找 end <= start 的个数，即最大兼容下标
        p[j] = bisect_right(ends, ordered[j - 1].start, 0, j - 1)
    return p


def solve(tasks: Sequence[Task]) -> Result:
    """返回最优总收益与一个最优任务集合（按时间先后排序）。"""
    ordered = sort_tasks(tasks)
    n = len(ordered)
    if n == 0:
        return Result(max_value=0, selected=[])

    p = predecessors(ordered)
    dp = [0] * (n + 1)
    for j in range(1, n + 1):
        value = ordered[j - 1].value
        dp[j] = max(dp[j - 1], dp[p[j]] + value)

    selected: list[str] = []
    j = n
    while j > 0:
        if dp[j] == dp[p[j]] + ordered[j - 1].value:
            selected.append(ordered[j - 1].task_id)
            j = p[j]
        else:
            j -= 1
    selected.reverse()
    return Result(max_value=dp[n], selected=selected)


def solve_with_table(tasks: Sequence[Task]) -> tuple[Result, list[Task], list[int], list[int]]:
    """给可视化用：额外返回排序后的任务、p 数组、dp 数组。"""
    ordered = sort_tasks(tasks)
    n = len(ordered)
    p = predecessors(ordered)
    dp = [0] * (n + 1)
    for j in range(1, n + 1):
        dp[j] = max(dp[j - 1], dp[p[j]] + ordered[j - 1].value)
    return solve(tasks), ordered, p, dp
