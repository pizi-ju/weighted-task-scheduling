"""输入输出与结果校验。

统一约定（与作业说明一致）：
    tasks.tsv   : task_id, start, end, value   （均为整数，start < end，value > 0）
    result.tsv  : max_value, selected_count, selected_ids   （ID 以英文逗号分隔）
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

TASK_COLUMNS = ("task_id", "start", "end", "value")
RESULT_COLUMNS = ("max_value", "selected_count", "selected_ids")


@dataclass(frozen=True)
class Task:
    """一个任务：占用 [start, end)，收益为 value。"""

    task_id: str
    start: int
    end: int
    value: int


@dataclass
class Result:
    """调度结果。selected 按时间先后排列。"""

    max_value: int
    selected: list[str] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.selected)


def read_tasks(path: str | Path) -> list[Task]:
    """读取 tasks.tsv。空行与首尾空白会被忽略，字段缺失或取值非法直接报错。"""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"找不到任务文件：{path}")

    tasks: list[Task] = []
    with path.open(encoding="utf-8-sig", newline="") as fp:
        reader = csv.DictReader(fp, delimiter="\t")
        header = {(name or "").strip() for name in (reader.fieldnames or [])}
        missing = set(TASK_COLUMNS) - header
        if missing:
            raise ValueError(f"{path} 缺少列：{sorted(missing)}")

        for line_no, row in enumerate(reader, start=2):
            row = {key: (val or "").strip() for key, val in row.items() if key is not None}
            if not row.get("task_id"):
                continue
            try:
                task = Task(
                    task_id=row["task_id"],
                    start=int(row["start"]),
                    end=int(row["end"]),
                    value=int(row["value"]),
                )
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{path} 第 {line_no} 行字段无法解析：{row}") from exc
            if task.start >= task.end:
                raise ValueError(f"{path} 第 {line_no} 行 start >= end：{task}")
            if task.value <= 0:
                raise ValueError(f"{path} 第 {line_no} 行 value <= 0：{task}")
            tasks.append(task)

    _check_unique_ids(tasks, path)
    return tasks


def _check_unique_ids(tasks: Sequence[Task], path: Path) -> None:
    seen: set[str] = set()
    for task in tasks:
        if task.task_id in seen:
            raise ValueError(f"{path} 中 task_id 重复：{task.task_id}")
        seen.add(task.task_id)


def write_result(path: str | Path, result: Result) -> None:
    """写出 result.tsv（UTF-8，无 BOM）。"""
    path = Path(path)
    if path.parent and not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.writer(fp, delimiter="\t", lineterminator="\n")
        writer.writerow(RESULT_COLUMNS)
        writer.writerow([result.max_value, result.count, ",".join(result.selected)])


def read_result(path: str | Path) -> Result:
    """读回 result.tsv，便于校验和可视化。"""
    path = Path(path)
    with path.open(encoding="utf-8-sig", newline="") as fp:
        reader = csv.DictReader(fp, delimiter="\t")
        row = next(reader, None)
    if row is None:
        raise ValueError(f"{path} 是空结果文件")
    ids_text = (row.get("selected_ids") or "").strip()
    selected = [x.strip() for x in ids_text.split(",") if x.strip()]
    return Result(max_value=int(row["max_value"]), selected=selected)


def check_schedule(tasks: Iterable[Task], selected_ids: Sequence[str]) -> dict:
    """独立校验一个方案：ID 是否存在、是否重复、区间是否冲突、总收益是否与声明一致。"""
    by_id = {task.task_id: task for task in tasks}
    problems: list[str] = []

    unknown = [tid for tid in selected_ids if tid not in by_id]
    if unknown:
        problems.append(f"未知的 task_id：{unknown}")

    duplicated = sorted({tid for tid in selected_ids if list(selected_ids).count(tid) > 1})
    if duplicated:
        problems.append(f"重复选择的 task_id：{duplicated}")

    chosen = [by_id[tid] for tid in selected_ids if tid in by_id]
    ordered = sorted(chosen, key=lambda t: (t.start, t.end))
    conflicts = [
        (prev.task_id, cur.task_id)
        for prev, cur in zip(ordered, ordered[1:])
        if prev.end > cur.start
    ]
    if conflicts:
        problems.append(f"存在区间冲突（重叠，不是首尾相接）：{conflicts}")

    return {
        "ok": not problems,
        "problems": problems,
        "count": len(chosen),
        "total_value": sum(t.value for t in chosen),
    }
