import tempfile
import unittest
from pathlib import Path

import numpy as np

from outils.lecture import charger_mesure, lire_fichier


class LectureTests(unittest.TestCase):
    def setUp(self):
        self.temporaire = tempfile.TemporaryDirectory()
        self.racine = Path(self.temporaire.name)

    def tearDown(self):
        self.temporaire.cleanup()

    def test_lire_csv_thorlabs(self):
        fichier = self.racine / "spectre.csv"
        fichier.write_text(
            "#Thorlabs FTS\n"
            "#Date;20261116\n"
            "#Time;17441362\n"
            "#IntegrationTime;200.000000\n"
            "[Data]\n"
            "195.6379395;-0.0000832966\n"
            "195.8380280;-0.0014925108\n"
            "[EndOfFile]\n",
            encoding="utf-8",
        )

        longueurs_onde, intensites, date, integration = lire_fichier(fichier)

        np.testing.assert_allclose(longueurs_onde, [195.6379395, 195.8380280])
        np.testing.assert_allclose(intensites, [-0.0000832966, -0.0014925108])
        self.assertEqual(date, "2026-11-16 17:44:13")
        self.assertAlmostEqual(integration, 0.2)

    def test_mesure_mixte_txt_csv_et_cache(self):
        dossier_mesure = self.racine / "mesure"
        dossier_mesure.mkdir()
        dossier_converties = self.racine / "converties"
        (dossier_mesure / "a.txt").write_text(
            "Date: Fri Oct 30 13:42:47 CET 2026\n"
            "Integration Time (sec): 1,000000E-1\n"
            ">>>>>Begin Spectral Data<<<<<\n"
            "195,6379395 1\n195,8380280 2\n",
            encoding="utf-8",
        )
        (dossier_mesure / "b.csv").write_text(
            "#Date;20261116\n"
            "#Time;17441362\n"
            "#IntegrationTime;200.000000\n"
            "[Data]\n"
            "195.6379395;3\n"
            "195.8380280;4\n"
            "[EndOfFile]\n",
            encoding="utf-8",
        )

        mesure = charger_mesure(dossier_mesure, dossier_converties)
        mesure_cachee = charger_mesure(dossier_mesure, dossier_converties)

        self.assertEqual(mesure["intensites"].shape, (2, 2))
        np.testing.assert_allclose(mesure["intensites"], [[1, 2], [3, 4]])
        np.testing.assert_array_equal(mesure_cachee["fichiers"], mesure["fichiers"])
        self.assertTrue((dossier_converties / "mesure.npz").exists())


if __name__ == "__main__":
    unittest.main()
