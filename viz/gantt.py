"""把一次调度结果渲染成自包含的 HTML 甘特图（无第三方依赖）。

用法（仓库根目录）：
    python viz/gantt.py --tasks samples/small_tasks.tsv --out results/gantt.html
    python viz/gantt.py --tasks student_data/02_scheduling/medium_1k/tasks.tsv \
                        --out results/medium_1k.html --max-rows 60

生成的 HTML 直接用浏览器打开即可，便于答辩现场演示。
"""

from __future__ import annotations

import argparse
import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scheduler import dp, greedy, io  # noqa: E402

PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>任务调度结果 · {title}</title>
<style>
  :root {{ --ink:#12303a; --teal:#0f766e; --teal-soft:#ccfbf1; --line:#e2e8f0; --muted:#64748b; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:32px 40px 64px; font-family:"Segoe UI","Microsoft YaHei",system-ui,sans-serif;
         color:var(--ink); background:#f6f8fa; }}
  header {{ background:var(--ink); color:#fff; padding:22px 28px; border-radius:10px; margin-bottom:24px; }}
  header .kicker {{ font-size:11px; letter-spacing:.22em; text-transform:uppercase; color:#9fb3bb; }}
  header h1 {{ margin:6px 0 0; font-size:24px; font-weight:600; }}
  .cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:14px; margin-bottom:24px; }}
  .card {{ background:#fff; border:1px solid var(--line); border-radius:10px; padding:16px 18px; }}
  .card .label {{ font-size:12px; color:var(--muted); }}
  .card .value {{ font-size:24px; font-weight:600; margin-top:6px; font-variant-numeric:tabular-nums; }}
  section {{ background:#fff; border:1px solid var(--line); border-radius:10px; padding:20px 22px; margin-bottom:22px; }}
  h2 {{ font-size:15px; margin:0 0 14px; font-weight:600; }}
  .row {{ display:grid; grid-template-columns:150px 1fr 118px; align-items:center; gap:12px; height:26px; }}
  .row .name {{ font-size:12px; color:var(--muted); font-family:ui-monospace,Consolas,monospace; }}
  .track {{ position:relative; height:14px; background:#f1f5f9; border-radius:4px; }}
  .bar {{ position:absolute; top:0; height:14px; border-radius:3px; background:var(--teal); }}
  .bar.idle {{ background:#cbd5e1; }}
  .row .meta {{ font-size:12px; color:var(--muted); text-align:right; font-variant-numeric:tabular-nums; }}
  .axis {{ display:grid; grid-template-columns:150px 1fr 118px; gap:12px; margin-bottom:8px; }}
  .axis .ticks {{ position:relative; height:16px; font-size:11px; color:var(--muted); }}
  .axis .ticks span {{ position:absolute; transform:translateX(-50%); }}
  .note {{ font-size:12px; color:var(--muted); margin-top:10px; }}
  .empty {{ color:var(--muted); font-size:13px; }}
</style>
</head>
<body>
<header>
  <div class="kicker">Advanced Algorithm Design and Analysis · 02</div>
  <h1>任务调度与资源分配 · {title}</h1>
</header>
<div class="cards">{cards}</div>
<section>
  <h2>最优方案甘特图（深色为选中的任务）</h2>
  {axis}
  {selected_rows}
  <p class="note">横轴为任务时间跨度 [time_start, time_end)。</p>
</section>
<section>
  <h2>全部任务（前 {max_rows} 条，灰色为未选中）</h2>
  {axis_all}
  {all_rows}
</section>
</body>
</html>
"""


def _fmt(value: float) -> str:
    return f"{value:,.0f}" if abs(value) >= 1 else f"{value:.3f}"


def render(tasks: list[io.Task], title: str, max_rows: int) -> str:
    if not tasks:
        return PAGE.format(
            title=html.escape(title),
            cards='<div class="card"><div class="label">状态</div><div class="value">空数据</div></div>',
            axis="",
            selected_rows='<p class="empty">没有任务。</p>',
            axis_all="",
            all_rows="",
            max_rows=0,
        )

    result = dp.solve(tasks)
    greedy_result = greedy.solve(tasks)
    check = io.check_schedule(tasks, result.selected)
    chosen = set(result.selected)

    lo = min(t.start for t in tasks)
    hi = max(t.end for t in tasks)
    span = max(hi - lo, 1)
    busy = sum(t.end - t.start for t in tasks if t.task_id in chosen)

    def bar(task: io.Task, selected: bool) -> str:
        left = (task.start - lo) / span * 100.0
        width = max((task.end - task.start) / span * 100.0, 0.4)
        cls = "bar" if selected else "bar idle"
        return f'<div class="{cls}" style="left:{left:.3f}%;width:{width:.3f}%" title="{html.escape(task.task_id)}"></div>'

    def row(task: io.Task, selected: bool) -> str:
        return (
            '<div class="row">'
            f'<div class="name">{html.escape(task.task_id)}</div>'
            f'<div class="track">{bar(task, selected)}</div>'
            f'<div class="meta">{task.start}–{task.end} · {task.value}</div>'
            "</div>"
        )

    ticks = []
    for i in range(6):
        pos = i / 5 * 100.0
        ticks.append(f'<span style="left:{pos:.1f}%">{_fmt(lo + span * i / 5)}</span>')
    axis = f'<div class="axis"><div></div><div class="ticks">{"".join(ticks)}</div><div></div></div>'

    ordered_selected = [t for t in sorted(tasks, key=lambda t: (t.start, t.end)) if t.task_id in chosen]
    selected_rows = "".join(row(t, True) for t in ordered_selected) or '<p class="empty">未选中任何任务。</p>'

    limited = sorted(tasks, key=lambda t: (t.start, t.end))[:max_rows]
    all_rows = "".join(row(t, t.task_id in chosen) for t in limited)

    cards = "".join(
        f'<div class="card"><div class="label">{label}</div><div class="value">{value}</div></div>'
        for label, value in (
            ("最优总收益", f"{result.max_value:,}"),
            ("选中 / 全部任务", f"{result.count} / {len(tasks)}"),
            ("设备时间利用率", f"{busy / span * 100.0:.1f}%"),
            ("贪心（最早结束）收益", f"{greedy_result.max_value:,}"),
            ("是否合法", "通过" if check["ok"] else "未通过"),
        )
    )

    return PAGE.format(
        title=html.escape(title),
        cards=cards,
        axis=axis,
        selected_rows=selected_rows,
        axis_all=axis,
        all_rows=all_rows,
        max_rows=len(limited),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="把调度结果渲染成 HTML 甘特图")
    parser.add_argument("--tasks", required=True, help="tasks.tsv 路径")
    parser.add_argument("--out", default="results/gantt.html", help="输出 HTML 路径")
    parser.add_argument("--title", default=None, help="标题（默认取文件名）")
    parser.add_argument("--max-rows", type=int, default=60, help="全部任务区最多显示多少行")
    args = parser.parse_args(argv)

    tasks_path = Path(args.tasks)
    tasks = io.read_tasks(tasks_path)
    title = args.title or tasks_path.parent.name or tasks_path.stem

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(tasks, title, args.max_rows), encoding="utf-8")

    result = dp.solve(tasks)
    print(f"任务数 {len(tasks)}，最优收益 {result.max_value}，选中 {result.count} 个任务")
    print(f"甘特图写入 {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
