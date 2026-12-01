"""Fighting over a space two units share (occupancy.py): enemies hit the one with the lowest HP, area damage hits
everyone there, and your swing hits either one, evenly.

Acceptance tests; the rest are in tests/integration/test_shared_fighting.py."""
import unittest
from unittest import mock
import pygame
from cruel.entities import enemies
from tests import support
from tests.helpers.gamemanager import keyDown as pressKey
from tests.helpers.unit_sizes import OccupancyTest


class SwingingTests(OccupancyTest):
    def setUp(self):
        super().setUp()
        support.placePlayer(self.game, self.middle - 1)
        self.game.PlayerLookPosition = self.middle
        self.goblin, self.rat = self.put(self.middle, enemies.Goblin()), self.put(self.middle, enemies.DireRat())
        self.goblin.hp = self.rat.hp = 100
        self.game.enemyMove = False

    def swing(self):
        with mock.patch.object(self.game, "enemyDodge", side_effect=lambda target, damage, position: 1):
            pressKey(self.game, pygame.K_e)

    def test_a_swing_at_a_shared_space_hits_one_of_them_and_takes_your_action(self):
        self.swing()
        self.assertEqual(sorted((self.goblin.hp, self.rat.hp)), [99, 100], "one of them took the blow")
        self.assertTrue(self.game.enemyMove)
        self.assertEqual(self.game.focus, "map", "no window to choose from")

    def test_either_one_can_be_hit_evenly(self):
        for _ in range(40):
            self.swing()
            self.game.enemyMove = False
        self.assertLess(self.goblin.hp, 100)
        self.assertLess(self.rat.hp, 100)
        self.assertEqual(self.goblin.hp + self.rat.hp, 200 - 40)


if __name__ == "__main__":
    unittest.main()
