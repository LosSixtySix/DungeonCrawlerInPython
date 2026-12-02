"""An enemy chasing you steps toward you from whichever side it's on, diagonals included: from up and to the right it
steps left or down, never right or up (away from you), so it doesn't stand beside you hitting the wrong wall.

Integration tests: wild enemies on an open floor, and one boxed in by walls."""
import random
import unittest
from unittest import mock
from cruel.entities import enemies
from cruel.world import expansion
from cruel.world import wall
from tests import support
from tests.helpers.expansion import blankFloor, middleOf

ENEMY, WALL = 5, 2


class ChasingTest(unittest.TestCase):
    """An open floor with you in the middle."""

    def setUp(self):
        random.seed(4)
        self.game = support.newGame()
        blankFloor(self.game)
        self.you = middleOf(self.game)
        support.placePlayer(self.game, self.you)
        self.rowLength = self.game.rowLength

    def put(self, unit, spot):
        self.game.grid[spot] = [ENEMY, 1, unit]
        self.game.EnemyPositions.add(spot)
        unit.lastPlayerPosition = self.you
        return unit

    def act(self, spot, unit, verticalFirst):
        """One action of the unit on spot, with its coin flip (up or down first, or sideways first) forced."""
        with mock.patch("cruel.core.gamemanager.rand.randint", return_value=1 if verticalFirst else 0):
            return self.game.enemyAct(spot, unit, {}, expansion.beginTurn(self.game))[0]

    def distance(self, spot):
        """Steps from spot to you."""
        return abs(spot // self.rowLength - self.you // self.rowLength) + abs(spot % self.rowLength - self.you % self.rowLength)


class DiagonalTests(ChasingTest):
    def test_from_every_diagonal_either_step_comes_beside_you(self):
        for rowOffset in (-1, 1):
            for columnOffset in (-1, 1):
                for verticalFirst in (True, False):
                    with self.subTest(rowOffset=rowOffset, columnOffset=columnOffset, verticalFirst=verticalFirst):
                        self.setUp()
                        start = self.you + rowOffset * self.rowLength + columnOffset
                        goblin = self.put(enemies.Goblin(), start)
                        self.assertEqual(self.distance(self.act(start, goblin, verticalFirst)), 1)

    def test_from_two_rows_down_and_two_columns_left_it_gets_closer(self):
        start = self.you + 2 * self.rowLength - 2
        for verticalFirst in (True, False):
            with self.subTest(verticalFirst=verticalFirst):
                self.setUp()
                goblin = self.put(enemies.Goblin(), start)
                self.assertEqual(self.distance(self.act(start, goblin, verticalFirst)), 3)

    def test_a_chieftain_up_and_right_steps_round_its_walls_to_you(self):
        start = self.you - self.rowLength + 1
        self.game.grid[start + 1] = [WALL, 1, wall.StoneWall()]               # on its right, away from you
        self.game.grid[start + self.rowLength] = [WALL, 1, wall.StoneWall()]  # under it, on your right
        chieftain = self.put(enemies.GoblinChief(), start)
        self.assertEqual(self.act(start, chieftain, verticalFirst=False), start - 1, "it steps left, above you")
        self.assertEqual(self.game.grid[start + 1][2].hp, wall.StoneWall().hp, "it never hits the wall away from you")


if __name__ == "__main__":
    unittest.main()
