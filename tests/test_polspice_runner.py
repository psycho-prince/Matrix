import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from research.cmb_anomaly.polspice_runner import build_parameters


class PolSpiceParameterTests(unittest.TestCase):
    def test_explicit_temperature_only_validation_settings(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            params = build_parameters(root / "map.fits", root / "mask.fits", root, 383)
            self.assertEqual(params["polarization"], "NO")
            self.assertEqual(params["subav"], "YES")
            self.assertEqual(params["subdipole"], "YES")
            self.assertEqual(params["nlmax"], "383")
            self.assertEqual(params["dry"], "NO")
            self.assertEqual(params["fits_out"], "YES")
            self.assertEqual(params["apodizesigma"], "NO")
            self.assertEqual(params["thetamax"], "NO")

    def test_output_paths_are_isolated(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            params = build_parameters(root / "map.fits", root / "mask.fits", root)
            self.assertEqual(Path(params["clfile"]).parent, root)
            self.assertEqual(Path(params["corfile"]).parent, root)


if __name__ == "__main__":
    unittest.main()
