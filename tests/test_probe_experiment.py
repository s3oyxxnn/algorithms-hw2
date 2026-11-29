import os
import tempfile
import unittest
from pathlib import Path

from experiments.probe_experiment import run_experiment, theoretical_cost


class ProbeExperimentTests(unittest.TestCase):
    def test_theoretical_cost_returns_success_and_failure_costs(self):
        for load_factor in (0.25, 2.0, 4.0):
            with self.subTest(load_factor=load_factor):
                successful, unsuccessful = theoretical_cost(load_factor)

                self.assertAlmostEqual(successful, 1 + load_factor / 2)
                self.assertAlmostEqual(unsuccessful, load_factor)

    def test_small_experiment_returns_rows_and_writes_output_files(self):
        load_factors = (0.25, 0.5)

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
                    self.assertEqual(len(row), 5)
                    self.assertEqual(row[0], load_factor)
                    successful, unsuccessful = theoretical_cost(load_factor)
                    self.assertAlmostEqual(row[2], successful)
                    self.assertAlmostEqual(row[4], unsuccessful)

            csv_path = Path(temporary_directory, "experiments", "results.csv")
            svg_path = Path(
                temporary_directory,
                "experiments",
                "probe_results.svg",
            )
            self.assertTrue(csv_path.is_file())
            self.assertTrue(svg_path.is_file())
            self.assertTrue(svg_path.read_text(encoding="utf-8").startswith("<svg"))


if __name__ == "__main__":
    unittest.main()
