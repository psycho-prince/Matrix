import importlib.util
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

MODULE = Path(__file__).resolve().parents[1] / "research" / "cmb-anomaly" / "polspice_runner.py"
SPEC = importlib.util.spec_from_file_location("polspice_runner", MODULE)
POLSPICE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(POLSPICE)


class PolSpiceParameterTests(unittest.TestCase):
    def test_explicit_temperature_only_matched_settings(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            params = POLSPICE.build_parameters(root / "map.fits", root / "mask.fits", root, 383)
            self.assertEqual(params["polarization"], "NO")
            # Inputs are preprocessed once upstream and shared by both estimators.
            self.assertEqual(params["subav"], "NO")
            self.assertEqual(params["subdipole"], "NO")
            self.assertEqual(params["nlmax"], "383")
            self.assertEqual(params["dry"], "NO")
            self.assertEqual(params["fits_out"], "NO")
            self.assertEqual(params["apodizesigma"], "NO")
            self.assertEqual(params["thetamax"], "NO")
            self.assertTrue(params["clfile"].endswith("polspice_cl.txt"))
            self.assertTrue(params["corfile"].endswith("polspice_correlation.txt"))

    def test_output_paths_are_isolated(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            params = POLSPICE.build_parameters(root / "map.fits", root / "mask.fits", root)
            self.assertEqual(Path(params["clfile"]).parent, root)
            self.assertEqual(Path(params["corfile"]).parent, root)


if __name__ == "__main__":
    unittest.main()
