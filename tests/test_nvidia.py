import subprocess
import unittest
from unittest.mock import patch

from gpuwatch.backends.nvidia import NvidiaBackend, parse

DATA = ("1, NVIDIA RTX A6000, 0, 0, 49152, 68.5, 300\n"
        "0, NVIDIA A100, 87, 10240, 40960, 310.2, 400\n")


class ParseTests(unittest.TestCase):
    def test_parse(self):
        gpus = parse(DATA)
        self.assertEqual([gpu.index for gpu in gpus], [0, 1])
        self.assertEqual(gpus[0].name, "NVIDIA A100")
        self.assertEqual(gpus[0].util, 87)
        self.assertEqual(gpus[0].mem_used, 10240)
        self.assertEqual(gpus[0].power, 310.2)
        self.assertEqual(gpus[1].power_limit, 300)

    def test_missing_metrics(self):
        gpus = parse("1, B, [N/A], 1, 5, [N/A], [Not Supported]\n")
        self.assertIsNone(gpus[0].util)
        self.assertIsNone(gpus[0].power)
        self.assertIsNone(gpus[0].power_limit)

    def test_bad(self):
        for data in ("", "bad", "0, A, 111, 2, 4", "0, A, 1, 1, 0",
                     "0, A, 1, 1, 10, -1, 100", "0, A, 1, 1, 10, 5, 0"):
            with self.assertRaises(ValueError):
                parse(data)


class SampleTests(unittest.TestCase):
    @patch("gpuwatch.backends.nvidia.subprocess.check_output")
    def test_recovery(self, query):
        backend = NvidiaBackend("/bin/true")
        query.side_effect = [FileNotFoundError(),
                             subprocess.TimeoutExpired("nvidia-smi", 5),
                             subprocess.CalledProcessError(1, "nvidia-smi"),
                             "bad", DATA]
        for _ in range(4):
            gpus, error = backend.sample()
            self.assertFalse(gpus)
            self.assertTrue(error)
        self.assertEqual(backend.sample()[0], parse(DATA))

    def test_unavailable(self):
        backend = NvidiaBackend("")
        self.assertFalse(backend.available())
        gpus, error = backend.sample()
        self.assertFalse(gpus)
        self.assertIn("nvidia-smi", error)


if __name__ == "__main__":
    unittest.main()
