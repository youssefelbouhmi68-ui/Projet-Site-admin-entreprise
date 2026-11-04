"""
Tests unitaires (aucune base MongoDB nécessaire).
    python -m unittest discover tests
"""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from models import Personnage, Monstre, Equipe  # noqa: E402
import game  # noqa: E402


class TestCombattant(unittest.TestCase):
    def test_defense_reduit_les_degats(self):
        guerrier = Personnage("Guerrier", 15, 10, 100)
        self.assertEqual(guerrier.recevoir_degats(25), 15)
        self.assertEqual(guerrier.pv, 85)

    def test_degats_jamais_negatifs(self):
        chevalier = Personnage("Chevalier", 17, 15, 120)
        self.assertEqual(chevalier.recevoir_degats(10), 0)
        self.assertEqual(chevalier.pv, 120)

    def test_pv_jamais_negatifs(self):
        gob = Monstre("Gobelin", 10, 5, 50)
        gob.recevoir_degats(999)
        self.assertEqual(gob.pv, 0)
        self.assertFalse(gob.est_vivant())

    def test_attaque_utilise_defense_de_la_cible(self):
        sorcier = Personnage("Sorcier", 25, 3, 70)
        golem = Monstre("Golem", 30, 25, 250)
        self.assertEqual(sorcier.attaquer(golem), 0)
        self.assertEqual(golem.attaquer(sorcier), 27)

    def test_depuis_dict_invalide(self):
        with self.assertRaises(ValueError):
            Personnage.depuis_dict({"nom": "X", "attaque": 1})
        with self.assertRaises(ValueError):
            Monstre.depuis_dict({"nom": "X", "attaque": 1, "defense": 1, "pv": 0})


class TestEquipe(unittest.TestCase):
    def test_pas_de_doublon_et_taille_max(self):
        eq = Equipe(3)
        eq.ajouter(Personnage("Mage", 20, 5, 80))
        with self.assertRaises(ValueError):
            eq.ajouter(Personnage("Mage", 20, 5, 80))
        eq.ajouter(Personnage("Archer", 18, 7, 90))
        eq.ajouter(Personnage("Moine", 19, 9, 95))
        self.assertTrue(eq.est_complete())
        with self.assertRaises(ValueError):
            eq.ajouter(Personnage("Voleur", 22, 8, 85))

    def test_retirer_dernier(self):
        eq = Equipe(3)
        self.assertIsNone(eq.retirer_dernier())
        eq.ajouter(Personnage("Mage", 20, 5, 80))
        self.assertEqual(eq.retirer_dernier().nom, "Mage")
        self.assertEqual(len(eq), 0)


class TestCombat(unittest.TestCase):
    def _equipe(self, *persos):
        eq = Equipe(len(persos))
        for p in persos:
            eq.ajouter(p)
        return eq

    def test_victoire(self):
        eq = self._equipe(Personnage("Sorcier", 25, 3, 70),
                          Personnage("Berserker", 23, 6, 105),
                          Personnage("Voleur", 22, 8, 85))
        with mock.patch("builtins.print"):
            self.assertTrue(game.combattre_vague(eq, Monstre("Gobelin", 10, 5, 50), 1, attendre=False))

    def test_equipe_attaque_avant_le_monstre(self):
        # Le monstre meurt au premier coup : aucun personnage ne doit être touché
        eq = self._equipe(Personnage("Sorcier", 25, 3, 70))
        with mock.patch("builtins.print"):
            game.combattre_vague(eq, Monstre("Rat", 99, 0, 10), 1, attendre=False)
        self.assertEqual(eq.personnages[0].pv, 70)

    def test_defaite(self):
        eq = self._equipe(Personnage("Paladin", 14, 12, 110))
        with mock.patch("builtins.print"):
            self.assertFalse(game.combattre_vague(eq, Monstre("Golem", 30, 25, 250), 1, attendre=False))
        self.assertFalse(eq.est_en_vie())

    def test_pas_de_boucle_infinie(self):
        # Personne ne peut blesser personne : le combat doit s'arrêter
        eq = self._equipe(Personnage("Chevalier", 17, 15, 120))
        with mock.patch("builtins.print"):
            self.assertTrue(game.combattre_vague(eq, Monstre("Mur", 10, 50, 100), 1, attendre=False))


if __name__ == "__main__":
    unittest.main()
