"""全数据集基准：对 02_scheduling 的五组数据跑 DP 与贪心，记录时间与内存峰值。

用法（仓库根目录）：
    python bench/run_bench.py
    python bench/run_bench.py --data-root "C:/.../student_data/02_scheduling"
    python bench/run_bench.py --repeat 3

输出：results/summary.tsv（n, max_value, selected_count, dp_ms, greedy_value,
greedy_gap, peak_mem_mb, utilization）
"""

from __future__ import annotations

import argparse
import csv
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scheduler import dp, greedy, io  # noqa: E402

DATASETS = ("medium_1k", "large_10k", "dense_10k", "sparse_10k", "stress_100k")


def bench_one(tasks_path: Path, repeat: int) -> dict:
    load_start = time.perf_counter()
    tasks = io.read_tasks(tasks_path)
    load_ms = (time.perf_counter() - load_start) * 1000.0

    dp_times: list[float] = []
    peak_mb = 0.0
    result = None
    for _ in range(repeat):
        tracemalloc.start()
        start = time.perf_counter()
        result = dp.solve(tasks)
        dp_times.append((time.perf_counter() - start) * 1000.0)
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        peak_mb = max(peak_mb, peak / 1024 / 1024)

    greedy_result = greedy.solve(tasks)
    check = io.check_schedule(tasks, result.selected)

    span_start = min(t.start for t in tasks)
    span_end = max(t.end for t in tasks)
    span = max(span_end - span_start, 1)
    chosen = set(result.selected)
    busy = sum(t.end - t.start for t in tasks if t.task_id in chosen)

    return {
        "dataset": tasks_path.parent.name,
        "n": len(tasks),
        "max_value": result.max_value,
        "selected_count": result.count,
        "selected_ids": ",".join(result.selected),
        "dp_ms_mean": statistics.fmean(dp_times),
        "dp_ms_min": min(dp_times),
        "load_ms": load_ms,
        "greedy_value": greedy_result.max_value,
        "greedy_gap": result.max_value - greedy_result.max_value,
        "peak_mem_mb": peak_mb,
        "utilization_pct": busy / span * 100.0,
        "valid": check["ok"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="02_scheduling 全数据集基准")
    parser.add_argument(
        "--data-root",
        default=str(ROOT / "student_data" / "02_scheduling"),
        help="02_scheduling 数据目录（默认仓库内 student_data/02_scheduling）",
    )
    parser.add_argument("--out", default=str(ROOT / "results" / "summary.tsv"))
    parser.add_argument("--repeat", type=int, default=3, help="DP 计时重复次数（取均值与最小值）")
    args = parser.parse_args(argv)

    data_root = Path(args.data_root)
    if not data_root.exists():
        print(f"[错误] 数据目录不存在：{data_root}")
        print("      请按 README 把课程数据放到 student_data/02_scheduling，或用 --data-root 指定。")
        return 2

    rows = []
    for name in DATASETS:
        tasks_path = data_root / name / "tasks.tsv"
        if not tasks_path.exists():
            print(f"[跳过] {tasks_path} 不存在")
            continue
        print(f"[运行] {name} ...", flush=True)
        rows.append(bench_one(tasks_path, args.repeat))

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0].keys()), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: (f"{v:.3f}" if isinstance(v, float) else v) for k, v in row.items()})

    print()
    header = f"{'dataset':<12}{'n':>9}{'max_value':>11}{'count':>8}{'dp_ms':>10}{'greedy':>9}{'gap':>8}{'mem_MB':>9}{'util%':>8}"
    print(header)
    print("-" * len(header))
    for row in rows:
        print(
            f"{row['dataset']:<12}{row['n']:>9}{row['max_value']:>11}{row['selected_count']:>8}"
            f"{row['dp_ms_mean']:>10.2f}{row['greedy_value']:>9}{row['greedy_gap']:>8}"
            f"{row['peak_mem_mb']:>9.1f}{row['utilization_pct']:>8.1f}"
        )
    print(f"\n结果写入 {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
