"""带收益区间调度（weighted interval scheduling）核心包。

模块划分：
    io      —— tasks.tsv / result.tsv 读写与方案校验
    dp      —— 动态规划精确解（O(n log n)）
    greedy  —— 最早结束优先的贪心基线（对照用）
"""

from .io import Result, Task, check_schedule, read_result, read_tasks, write_result

__all__ = [
    "Result",
    "Task",
    "check_schedule",
    "read_result",
    "read_tasks",
    "write_result",
]
