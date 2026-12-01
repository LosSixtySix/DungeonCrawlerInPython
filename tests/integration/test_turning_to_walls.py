"""Every unit that hits a wall turns to face it first: enemies digging or burrowing toward you, faction goblins
digging, organizers breaking walls, and Dwellers mining, building and clearing.

Integration tests: each kind of wall swing, on an open floor."""
import random
import unittest
from cruel.entities import enemies
from cruel.world import dwellerbuilding
from cruel.world import dwellerwork
from cruel.world import expansion
from cruel.world import organizers
from cruel.world import quelling
from cruel.world import wall
from tests import support
from tests.helpers.expansion import blankFloor, middleOf

ENEMY, WALL = 5, 2
LEFT, RIGHT, UP, DOWN = 0, 1, 2, 3


class TurningToWallsTest(unittest.TestCase):
    """An open floor: a unit in the middle, facing left, with a stone wall on its right."""

    def setUp(self):
        random.seed(6)
        self.game = support.newGame()
        blankFloor(self.game)
        self.middle = middleOf(self.game)
        self.wallSpot = self.middle + 1
        self.game.grid[self.wallSpot] = [WALL, 1, wall.StoneWall()]

    def put(self, unit, spot=None):
        """unit on spot (the middle), facing away from the wall."""
        spot = self.middle if spot is None else spot
        unit.facing = LEFT
        self.game.grid[spot] = [ENEMY, 1, unit]
        self.game.EnemyPositions.add(spot)
        return unit

    def assertFacesTheWall(self, unit):
        self.assertEqual(unit.facing, RIGHT)


class EnemyTests(TurningToWallsTest):
    def test_an_enemy_digging_toward_you_turns_to_the_wall(self):
        chieftain = self.put(enemies.GoblinChief())
        support.placePlayer(self.game, self.middle + 4)
        chieftain.lastPlayerPosition = self.middle + 4
        self.game.enemyAct(self.middle, chieftain, {}, expansion.beginTurn(self.game))
        self.assertLess(self.game.grid[self.wallSpot][2].hp, wall.StoneWall().hp, "it hit the wall")
        self.assertFacesTheWall(chieftain)

    def test_a_burrowing_mole_turns_to_the_wall(self):
        mole = self.put(enemies.DireMole())
        support.placePlayer(self.game, self.middle + 4)
        mole.lastPlayerPosition = self.middle + 4
        self.game.enemyAct(self.middle, mole, {}, expansion.beginTurn(self.game))
        self.assertFacesTheWall(mole)

    def test_a_faction_goblin_digging_turns_to_the_wall(self):
        goblin = self.put(enemies.Goblin())
        expansion.digWall(self.game, self.middle, goblin, self.wallSpot, 1)
        self.assertFacesTheWall(goblin)

    def test_an_organizer_breaking_a_wall_faces_it(self):
        organizer = self.put(enemies.SpiralOrganizer())
        organizers.hitWall(self.game, self.middle, organizer, self.wallSpot)
        self.assertFacesTheWall(organizer)


class DwellerTests(TurningToWallsTest):
    def test_a_miner_turns_to_the_seam(self):
        miner = self.put(enemies.DwellerCitizen())
        dwellerwork.swing(self.game, self.middle, self.wallSpot, miner)
        self.assertFacesTheWall(miner)

    def test_a_dweller_clearing_rock_turns_to_it(self):
        dweller = self.put(enemies.DwellerCitizen())
        quelling.clear(self.game, self.middle, self.wallSpot, dweller)
        self.assertFacesTheWall(dweller)

    def test_a_builder_digging_out_its_site_turns_to_the_rock(self):
        builder = self.put(enemies.DwellerCitizen())
        plan = {"kind": "pen", "box": {self.wallSpot}, "walls": set(), "inside": frozenset({self.wallSpot}),
                "door": self.wallSpot, "outside": self.middle, "chests": []}
        dwellerbuilding.build(self.game, self.middle, builder, plan)
        self.assertLess(self.game.grid[self.wallSpot][2].hp, wall.StoneWall().hp, "it dug the rock")
        self.assertFacesTheWall(builder)

    def test_a_wall_above_turns_it_up(self):
        miner = self.put(enemies.DwellerCitizen())
        above = self.middle - self.game.rowLength
        self.game.grid[above] = [WALL, 1, wall.StoneWall()]
        dwellerwork.swing(self.game, self.middle, above, miner)
        self.assertEqual(miner.facing, UP)


if __name__ == "__main__":
    unittest.main()
