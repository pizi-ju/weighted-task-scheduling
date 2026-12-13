# weighted-task-scheduling

《高级算法设计与分析》课程大作业 · 参考题 02 **任务调度与资源分配**。

单设备、带收益的区间调度（weighted interval scheduling）：每个任务占用 `[start, end)`，
收益为 `value`；同一时间设备只能执行一个任务，首尾相接视为不冲突。
目标是选出互不冲突的任务子集，使**总收益**最大（不是任务数量最多）。

核心算法：按结束时间排序 + 二分求前驱 `p(j)` + 动态规划，时间 `O(n log n)`、空间 `O(n)`；
另附「最早结束优先」贪心作为对照组，用反例说明贪心为什么不最优。

## 1. 环境依赖

- Python ≥ 3.10
- **无第三方依赖**（仅标准库：`csv` / `bisect` / `argparse` / `tracemalloc` / `unittest`）

```bash
python --version          # 确认 3.10+
pip install -r requirements.txt   # 已无第三方包，可跳过
```

## 2. 数据放置

课程数据包中的 `02_scheduling` 目录放到仓库根下（默认不纳入版本库）：

```
student_data/02_scheduling/{medium_1k,large_10k,dense_10k,sparse_10k,stress_100k}/tasks.tsv
```

仓库自带 `samples/` 小样例，不依赖课程数据也能直接跑通。

## 3. 运行方式

```bash
# 小样例（作业说明里的例子，最优 11 = T1,T2,T4）
python main.py schedule --tasks samples/small_tasks.tsv --out result.tsv

# 课程数据：1000 / 10000 / 100000 个任务
python main.py schedule --tasks student_data/02_scheduling/medium_1k/tasks.tsv  --out result.tsv
python main.py schedule --tasks student_data/02_scheduling/large_10k/tasks.tsv   --out result.tsv
python main.py schedule --tasks student_data/02_scheduling/stress_100k/tasks.tsv --out result.tsv

# 用贪心基线求解（对照实验）
python main.py schedule --tasks samples/small_tasks.tsv --method greedy --out greedy.tsv

# DP vs 贪心对比（贪心有差距时返回码为 1，便于 CI 断言）
python main.py compare --tasks samples/greedy_counterexample.tsv

# 独立校验一个 result.tsv 是否合法（ID 存在、不重复、区间不冲突、收益一致）
python main.py check --tasks samples/small_tasks.tsv --result result.tsv

# 输出 HTML 甘特图（浏览器打开，答辩演示用）
python viz/gantt.py --tasks student_data/02_scheduling/medium_1k/tasks.tsv --out results/medium_1k.html

# 全数据集基准：时间 / 内存 / 与贪心的差距
python bench/run_bench.py --data-root student_data/02_scheduling

# 正确性测试（已知样例 + 与暴力枚举 oracle 的 300 组随机对拍）
python -m unittest discover -s tests -t . -v
```

`main.py schedule` 的参数：

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--tasks` | 必填 | `tasks.tsv` 路径 |
| `--out` | `result.tsv` | 输出结果文件 |
| `--method` | `dp` | `dp` 精确解 / `greedy` 贪心基线 / `brute` 暴力枚举（n ≤ 22） |

## 4. 输入输出格式

输入 `tasks.tsv`（制表符分隔，整数，`start < end`，`value > 0`）：

```
task_id	start	end	value
T0000001	1820	1855	61
T0000002	1285	1369	208
```

输出 `result.tsv`：

```
max_value	selected_count	selected_ids
11	3	T1,T2,T4
```

## 5. 样例输入 / 输出

`samples/small_tasks.tsv`：

```
task_id	start	end	value
T1	0	3	5
T2	3	5	4
T3	0	5	8
T4	5	6	2
```

运行结果：

```
任务数            : 4
max_value         : 11
selected_count    : 3
selected_ids      : T1,T2,T4
总收益复核        : 11  (一致)
设备时间利用率    : 100.0%  (占用 6 / 跨度 6)
求解耗时          : 0.025 ms
结果写入          : result.tsv
```

贪心反例（`samples/greedy_counterexample.tsv`）：`A(0-2,1) B(2-4,1) C(0-4,10) D(4-5,1)`。
最早结束优先会选 `A,B,D` 共 3，而最优是 `C,D` 共 11 —— 这就是必须用 DP 的理由。

## 6. 算法说明

设任务按结束时间升序为 `T[1..n]`，`p(j)` 为满足 `end_i ≤ start_j` 的最大下标 `i < j`：

```
dp[0] = 0
dp[j] = max( dp[j-1],                      # 不选第 j 个任务
             dp[p(j)] + value[j] )         # 选第 j 个任务，接在 p(j) 之后
```

- 正确性：对 `j` 归纳。最优解要么不含 `T[j]`（值为 `dp[j-1]`），要么含 `T[j]`
  且其余任务都在 `p(j)` 之前（值为 `dp[p(j)] + value[j]`），两者取最大即最优。
- 复杂度：排序 `O(n log n)`；`n` 次二分共 `O(n log n)`；DP 与回溯 `O(n)`。空间 `O(n)`。
- 10 万任务实测在几十毫秒量级（见 `bench/run_bench.py` 生成的结果表）。

## 7. 目录结构

```
scheduling/
├─ main.py                # CLI：schedule / compare / check
├─ scheduler/
│  ├─ io.py               # tasks.tsv、result.tsv 读写与方案校验
│  ├─ dp.py               # 排序 + 二分 + DP + 方案还原
│  └─ greedy.py           # 最早结束优先贪心（对照组）
├─ tools/oracle.py        # 暴力枚举 oracle（对拍用）
├─ tests/                 # 已知样例 + 随机对拍（unittest）
├─ bench/run_bench.py     # 全数据集基准（时间 / 内存 / 贪心差距）
├─ viz/gantt.py           # HTML 甘特图
├─ samples/               # 自带小样例
├─ results/               # 基准与可视化输出（summary.tsv 为实验证据，随仓库提交）
├─ report/                # 课程报告（docx + pdf）
└─ TEAM.md                # 小组分工
```

## 8. 交付物

| 产物 | 位置 | 说明 |
| --- | --- | --- |
| 课程报告 | `report/大作业报告_任务调度.docx` | 6 页，含伪代码、正确性证明、复杂度与实验结果；同名 `.pdf` 为预览版 |
| 实验证据 | `results/summary.tsv` | 五组数据的时间、内存峰值与贪心差距，由 `bench/run_bench.py` 生成 |
| 演示材料 | `results/*.html` | 甘特图，现场用 `viz/gantt.py` 生成，不提交 |

报告中的数字全部来自 `results/summary.tsv`，重跑 `bench/run_bench.py` 即可复现。

## 9. 小组分工

详见 [`TEAM.md`](TEAM.md)：A 算法核心（刘宏宇）、B 策略对照与正确性（龚紫健）、
C 工程与工具链（布嘉棋）、D 实验与报告（沈吉源，组长）。

## 10. 已知限制

- 输入假定满足 `start < end`、`value > 0`、ID 唯一，遇到非法行会直接报错并指出行号。
- 暴力枚举 `--method brute` 只用于 `n ≤ 22` 的核对，不作为提交方案。
- 仅处理单设备；多设备/资源约束（题目标题中的「资源分配」推广）未实现，可作为拓展方向。
