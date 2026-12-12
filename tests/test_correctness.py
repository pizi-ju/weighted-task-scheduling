"""正确性测试：已知样例 + 与暴力 oracle 的随机对拍。

运行（仓库根目录）：
    python -m unittest discover -s tests -t . -v
"""

from __future__ import annotations

import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scheduler import dp, greedy, io  # noqa: E402
from tools.oracle import solve_brute  # noqa: E402

SAMPLE = ROOT / "samples" / "small_tasks.tsv"
COUNTEREXAMPLE = ROOT / "samples" / "greedy_counterexample.tsv"


class TestKnownCases(unittest.TestCase):
    def test_doc_small_example(self):
        """作业说明里的样例：最优 11，方案 T1,T2,T4。"""
        tasks = io.read_tasks(SAMPLE)
        result = dp.solve(tasks)
        self.assertEqual(result.max_value, 11)
        self.assertEqual(sorted(result.selected), ["T1", "T2", "T4"])
        self.assertTrue(io.check_schedule(tasks, result.selected)["ok"])

    def test_greedy_counterexample(self):
        """最早结束优先只能拿到 3，最优是 11（C,D）。"""
        tasks = io.read_tasks(COUNTEREXAMPLE)
        result = dp.solve(tasks)
        self.assertEqual(result.max_value, 11)
        self.assertEqual(result.selected, ["C", "D"])
        self.assertEqual(greedy.solve(tasks).max_value, 3)

    def test_empty_input(self):
        self.assertEqual(dp.solve([]).max_value, 0)
        self.assertEqual(dp.solve([]).selected, [])
        self.assertEqual(greedy.solve([]).max_value, 0)

    def test_single_task(self):
        tasks = [io.Task("only", 5, 9, 42)]
        self.assertEqual(dp.solve(tasks).selected, ["only"])

    def test_touching_intervals_are_compatible(self):
        tasks = [io.Task("a", 0, 3, 5), io.Task("b", 3, 6, 7)]
        self.assertEqual(dp.solve(tasks).max_value, 12)

    def test_all_overlapping_take_best(self):
        tasks = [io.Task("a", 0, 10, 5), io.Task("b", 1, 9, 20), io.Task("c", 2, 8, 7)]
        result = dp.solve(tasks)
        self.assertEqual(result.max_value, 20)
        self.assertEqual(result.selected, ["b"])

    def test_same_end_time(self):
        tasks = [io.Task(f"t{i}", 0, 5, v) for i, v in enumerate([3, 9, 1])]
        self.assertEqual(dp.solve(tasks).max_value, 9)

    def test_duplicated_interval_different_value(self):
        tasks = [io.Task("a", 0, 5, 4), io.Task("b", 0, 5, 9)]
        self.assertEqual(dp.solve(tasks).max_value, 9)


class TestAgainstOracle(unittest.TestCase):
    """随机小规模：DP 必须与暴力枚举的最优值完全一致，且方案必须合法。"""

    def test_random_vs_oracle(self):
        rng = random.Random(20261212)
        for case in range(300):
            n = rng.randint(0, 9)
            tasks = []
            for i in range(n):
                start = rng.randint(0, 20)
                end = start + rng.randint(1, 6)
                tasks.append(io.Task(f"T{i:02d}", start, end, rng.randint(1, 30)))
            dp_result = dp.solve(tasks)
            expected = solve_brute(tasks).max_value
            with self.subTest(case=case, n=n):
                self.assertEqual(dp_result.max_value, expected)
                check = io.check_schedule(tasks, dp_result.selected)
                self.assertTrue(check["ok"], check["problems"])
                self.assertEqual(check["total_value"], dp_result.max_value)


class TestIo(unittest.TestCase):
    def test_result_roundtrip(self):
        tmp = ROOT / "results"
        tmp.mkdir(exist_ok=True)
        path = tmp / "_roundtrip.tsv"
        io.write_result(path, io.Result(max_value=11, selected=["T1", "T2", "T4"]))
        loaded = io.read_result(path)
        self.assertEqual(loaded.max_value, 11)
        self.assertEqual(loaded.selected, ["T1", "T2", "T4"])
        path.unlink()

    def test_unknown_id_detected(self):
        tasks = io.read_tasks(SAMPLE)
        check = io.check_schedule(tasks, ["T1", "T9"])
        self.assertFalse(check["ok"])


if __name__ == "__main__":
    unittest.main()
