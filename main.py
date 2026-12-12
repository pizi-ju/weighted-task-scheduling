#!/usr/bin/env python3
"""带收益的任务调度 —— 命令行入口。

常用命令（在仓库根目录执行）：

    python main.py schedule --tasks student_data/02_scheduling/medium_1k/tasks.tsv --out result.tsv
    python main.py schedule --tasks ... --method greedy --out greedy.tsv
    python main.py compare  --tasks student_data/02_scheduling/greedy_counterexample.tsv
    python main.py check    --tasks ... --result result.tsv
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from scheduler import dp, greedy, io

METHODS = ("dp", "greedy", "brute")


def _load(tasks_path: str) -> list[io.Task]:
    return io.read_tasks(tasks_path)


def _run(method: str, tasks: list[io.Task]) -> tuple[io.Result, float]:
    start = time.perf_counter()
    if method == "dp":
        result = dp.solve(tasks)
    elif method == "greedy":
        result = greedy.solve(tasks)
    elif method == "brute":
        from tools.oracle import solve_brute

        result = solve_brute(tasks)
    else:  # pragma: no cover - argparse 已限制取值
        raise ValueError(f"未知方法：{method}")
    return result, (time.perf_counter() - start) * 1000.0


def _report(result: io.Result, tasks: list[io.Task], elapsed_ms: float, out: Path | None) -> None:
    check = io.check_schedule(tasks, result.selected)
    span_start = min((t.start for t in tasks), default=0)
    span_end = max((t.end for t in tasks), default=0)
    span = max(span_end - span_start, 1)
    busy = sum(
        task.end - task.start for task in tasks if task.task_id in set(result.selected)
    )
    utilization = busy / span * 100.0

    print(f"任务数            : {len(tasks)}")
    print(f"max_value         : {result.max_value}")
    print(f"selected_count    : {result.count}")
    print(f"selected_ids      : {','.join(result.selected) or '(空)'}")
    print(f"总收益复核        : {check['total_value']}  ({'一致' if check['ok'] else '不一致'})")
    print(f"设备时间利用率    : {utilization:.1f}%  (占用 {busy} / 跨度 {span})")
    print(f"求解耗时          : {elapsed_ms:.3f} ms")
    if out is not None:
        print(f"结果写入          : {out}")
    if not check["ok"]:
        for problem in check["problems"]:
            print(f"  [校验失败] {problem}")


def cmd_schedule(args: argparse.Namespace) -> int:
    tasks = _load(args.tasks)
    result, elapsed = _run(args.method, tasks)
    out = Path(args.out)
    io.write_result(out, result)
    _report(result, tasks, elapsed, out)
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    tasks = _load(args.tasks)
    dp_result, dp_ms = _run("dp", tasks)
    greedy_result, greedy_ms = _run("greedy", tasks)
    gap = dp_result.max_value - greedy_result.max_value
    print(f"任务数              : {len(tasks)}")
    print(f"DP 最优收益         : {dp_result.max_value}  ({dp_result.count} 个任务, {dp_ms:.3f} ms)")
    print(f"贪心收益            : {greedy_result.max_value}  ({greedy_result.count} 个任务, {greedy_ms:.3f} ms)")
    print(f"贪心差距            : {gap}  ({(gap / dp_result.max_value * 100.0) if dp_result.max_value else 0:.2f}%)")
    print(f"DP 方案             : {','.join(dp_result.selected) or '(空)'}")
    print(f"贪心方案            : {','.join(greedy_result.selected) or '(空)'}")
    return 0 if gap == 0 else 1


def cmd_check(args: argparse.Namespace) -> int:
    tasks = _load(args.tasks)
    result = io.read_result(args.result)
    check = io.check_schedule(tasks, result.selected)
    print(f"文件               : {args.result}")
    print(f"声明收益 / 实际收益 : {result.max_value} / {check['total_value']}")
    print(f"任务个数            : {check['count']}")
    print(f"结论                : {'通过' if check['ok'] else '不通过'}")
    for problem in check["problems"]:
        print(f"  [问题] {problem}")
    if result.max_value != check["total_value"]:
        print("  [问题] 声明收益与所选任务的实际收益不符")
        return 1
    return 0 if check["ok"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="带收益的任务调度（weighted interval scheduling）：DP 精确解、贪心基线、方案校验",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_schedule = sub.add_parser("schedule", help="求解一个 tasks.tsv 并写出 result.tsv")
    p_schedule.add_argument("--tasks", required=True, help="tasks.tsv 路径")
    p_schedule.add_argument("--out", default="result.tsv", help="输出 result.tsv 路径（默认 result.tsv）")
    p_schedule.add_argument("--method", choices=METHODS, default="dp", help="求解方法（默认 dp 精确解）")
    p_schedule.set_defaults(func=cmd_schedule)

    p_compare = sub.add_parser("compare", help="对比 DP 与贪心在同一数据上的结果")
    p_compare.add_argument("--tasks", required=True, help="tasks.tsv 路径")
    p_compare.set_defaults(func=cmd_compare)

    p_check = sub.add_parser("check", help="独立校验一个 result.tsv 是否合法")
    p_check.add_argument("--tasks", required=True, help="tasks.tsv 路径")
    p_check.add_argument("--result", required=True, help="result.tsv 路径")
    p_check.set_defaults(func=cmd_check)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
