import os
import tempfile
import unittest
from pathlib import Path

from experiments.compare_experiment import run_experiment


class CompareExperimentTests(unittest.TestCase):
    def test_small_comparison_returns_expected_rows_and_output_files(self):
        load_factors = (0.5, 0.25)

        with tempfile.TemporaryDirectory() as temporary_directory:
            previous_directory = os.getcwd()
            os.chdir(temporary_directory)
            Path("experiments").mkdir()
            try:
                results = run_experiment(
                    load_factors=load_factors,
                    trials=10,
                    seed=7,
                )
            finally:
                os.chdir(previous_directory)

            self.assertEqual(len(results), len(load_factors))
            for row, load_factor in zip(results, load_factors):
                with self.subTest(load_factor=load_factor):
                    self.assertEqual(len(row), 9)
                    self.assertEqual(row[0], load_factor)
                    self.assertAlmostEqual(row[2], 1 + load_factor / 2)
                    self.assertAlmostEqual(row[4], load_factor)
                    self.assertAlmostEqual(
                        row[6],
                        (1 + 1 / (1 - load_factor)) / 2,
                    )
                    self.assertAlmostEqual(
                        row[8],
                        (1 + 1 / (1 - load_factor) ** 2) / 2,
                    )

            linear_half_load = results[0]
            self.assertAlmostEqual(linear_half_load[6], 1.5)
            self.assertAlmostEqual(linear_half_load[8], 2.5)

            csv_path = Path(
                temporary_directory,
                "experiments",
                "compare_results.csv",
            )
            svg_path = Path(
                temporary_directory,
                "experiments",
                "compare_results.svg",
            )
            self.assertTrue(csv_path.is_file())
            self.assertTrue(svg_path.is_file())
            self.assertTrue(svg_path.read_text(encoding="utf-8").startswith("<svg"))


if __name__ == "__main__":
    unittest.main()
