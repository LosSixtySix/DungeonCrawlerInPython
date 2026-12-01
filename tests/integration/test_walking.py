"""The player's walk: stepping onto a next door tile draws you moving there over the step's action, with the camera
following, and you're drawn standing again once the step is done.

Integration tests; the walk's own timing is in tests/unit/test_walking.py."""
import unittest

import pygame

from cruel.core import realtime
from tests.helpers.gamemanager import LEFT, RIGHT, UP, keyDown, standInOpenFloor
from tests.support import newGame, placePlayer


class WalkTest(unittest.TestCase):
    def setUp(self):
        self.game = newGame()
        standInOpenFloor(self.game, facing=RIGHT)
        self.game.gameTime = 10_000
        self.game.playerReadyAt = 0
        self.start = self.game.playerPositionFlat

    def step(self, columns=1):
        """Steps the way the game loop does: the move, its action spent, then the walk followed."""
        positionBefore = self.game.playerPositionFlat
        self.game.movePlayer(positionBefore + columns)
        self.game.spendActions(1)
        self.game.enemyMove = False
        self.game.followWalk(positionBefore)

    def waitUntilReady(self):
        self.game.gameTime = self.game.playerReadyAt
        self.game.followWalk(self.game.playerPositionFlat)


class StartingAWalkTests(WalkTest):
    def test_stepping_to_the_next_tile_starts_a_walk_there(self):
        self.step()
        self.assertIsNotNone(self.game.walk)
        self.assertEqual((self.game.walk.fromPosition, self.game.walk.toPosition), (self.start, self.start + 1))

    def test_the_walk_lasts_until_you_can_act_again(self):
        self.step()
        self.assertEqual(self.game.walk.startedAt, self.game.gameTime)
        self.assertEqual(self.game.walk.length, realtime.cooldown(self.game.player.getSpeed()))

    def test_you_are_drawn_on_the_tile_you_left_as_the_step_starts(self):
        self.step()
        columns, rows, frame = self.game.walkView()
        self.assertEqual((columns, rows), (-1, 0))
        self.assertEqual(frame, 0)

    def test_being_moved_further_than_one_tile_is_not_a_walk(self):
        placePlayer(self.game, self.start + 3 * self.game.rowLength)
        self.game.followWalk(self.start)
        self.assertIsNone(self.game.walk)

    def test_standing_still_is_not_a_walk(self):
        self.game.followWalk(self.start)
        self.assertIsNone(self.game.walk)
        self.assertIsNone(self.game.walkView())


class FinishingAWalkTests(WalkTest):
    def test_you_stand_on_the_new_tile_once_the_step_is_done(self):
        self.step()
        self.waitUntilReady()
        self.assertIsNone(self.game.walk)

    def test_the_picture_keeps_moving_while_the_step_lasts(self):
        self.step()
        self.game.overlayChange = False
        self.game.gameTime += 100
        self.game.followWalk(self.game.playerPositionFlat)
        self.assertTrue(self.game.overlayChange)
        columns, _, _ = self.game.walkView()
        self.assertLess(abs(columns), 1)

    def test_being_moved_away_mid_step_ends_the_walk(self):
        self.step()
        placePlayer(self.game, self.start + 3 * self.game.rowLength)
        self.game.followWalk(self.game.playerPositionFlat)
        self.assertIsNone(self.game.walk)

    def test_a_new_floor_starts_you_standing(self):
        self.step()
        self.game.goToNewLevel()
        self.assertIsNone(self.game.walk)


class StridingTests(WalkTest):
    def test_your_feet_take_turns_step_after_step(self):
        self.step()
        firstStepFrame = self.game.walkView()[2]
        self.waitUntilReady()
        self.step()
        secondStepFrame = self.game.walkView()[2]
        self.assertEqual((firstStepFrame, secondStepFrame), (0, 2))

    def test_walking_left_draws_you_to_the_right_of_your_new_tile(self):
        self.game.player.playerDirection = LEFT
        self.step(columns=-1)
        columns, rows, _ = self.game.walkView()
        self.assertEqual((columns, rows), (1, 0))


class TurningMidStepTests(WalkTest):
    def test_pressing_another_way_mid_step_turns_you_at_once(self):
        self.step()
        keyDown(self.game, pygame.K_UP)
        self.assertEqual(self.game.player.playerDirection, UP)

    def test_the_step_you_are_in_still_ends_on_its_tile(self):
        self.step()
        keyDown(self.game, pygame.K_UP)
        self.assertEqual(self.game.playerPositionFlat, self.start + 1)
        self.assertEqual(self.game.walk.toPosition, self.start + 1)
        self.assertEqual(self.game.walkView()[:2], (-1, 0))

    def test_the_new_step_happens_once_you_are_ready(self):
        self.step()
        keyDown(self.game, pygame.K_UP)
        self.game.gameTime = self.game.playerReadyAt
        self.game.playQueuedKey()
        self.assertEqual(self.game.playerPositionFlat, self.start + 1 - self.game.rowLength)

    def test_aiming_a_throw_mid_step_does_not_turn_you(self):
        self.step()
        self.game.throwing = 0
        self.game.turnAtOnce(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP, mod=0), aiming=True)
        self.assertEqual(self.game.player.playerDirection, RIGHT)


if __name__ == "__main__":
    unittest.main()
