import unittest

from gpuwatch.cpu import parse_proc_stat, proc_usage

STAT = """cpu  100 0 50 850 0 0 0 0 0 0
cpu0 50 0 25 425 0 0 0 0 0 0
cpu1 50 0 25 425 0 0 0 0 0 0
intr 0
"""

NEXT = """cpu  140 0 60 900 0 0 0 0 0 0
cpu0 55 0 25 430 0 0 0 0 0 0
cpu1 85 0 35 470 0 0 0 0 0 0
"""


class ProcStatTests(unittest.TestCase):
    def test_parse(self):
        stats = parse_proc_stat(STAT)
        self.assertEqual(len(stats), 3)
        self.assertEqual(stats[0], (1000, 850))
        self.assertEqual(stats[1], (500, 425))

    def test_usage(self):
        overall, cores = proc_usage(parse_proc_stat(STAT), parse_proc_stat(NEXT))
        self.assertAlmostEqual(overall, 50.0)
        self.assertEqual(len(cores), 2)
        self.assertAlmostEqual(cores[0], 50.0)
        self.assertAlmostEqual(cores[1], 50.0)

    def test_idle(self):
        self.assertEqual(proc_usage(parse_proc_stat(STAT), parse_proc_stat(STAT)),
                         (None, []))

    def test_bad(self):
        for data in ("", "cpu0\n", "cpu 1 2 3 -4\n"):
            with self.assertRaises(ValueError):
                parse_proc_stat(data)


if __name__ == "__main__":
    unittest.main()
