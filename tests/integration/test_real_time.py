"""Real time (realtime.py): the world runs on a clock. Every unit acts on its own clock (every 250 ms at speed 1,
sooner when faster), the world takes a turn every 250 ms, and after each of your actions you're busy until it's done.
A key pressed while you're busy happens as soon as you're ready.

Integration tests."""
import os
import tempfile
import unittest
from unittest import mock

import pygame

from cruel.core import gamemanager, realtime
from cruel.entities import enemies
from cruel.inventory import recipes, relics
from cruel.world import wall
from tests.helpers.gamemanager import LEFT, keyDown, standInOpenFloor
from tests.support import newGame, openTile

FLOOR = 0
WALL = 2
ENEMY = 5
SECOND = 1000


class RealTimeTest(unittest.TestCase):
    def setUp(self):
        self.game = newGame()
        self.game.EnemyPositions = set()
        self.actions = {}  # unit -> how many times it acted

    def putGoblin(self, speed=1):
        goblin = enemies.Goblin()
        goblin.speed = speed
        spot = openTile(self.game)
        self.game.grid[spot] = [ENEMY, 1, goblin]
        self.game.EnemyPositions.add(spot)
        return goblin

    def countActions(self, milliseconds):
        """Let milliseconds pass with every unit standing still, counting how often each one acts."""
        def act(spot, unit, *contexts):
            self.actions[unit] = self.actions.get(unit, 0) + 1
            return spot, unit
        with mock.patch.object(self.game, "enemyAct", side_effect=act):
            realtime.advance(self.game, milliseconds)


class UnitClockTests(RealTimeTest):
    def test_a_speed_one_unit_acts_four_times_a_second(self):
        goblin = self.putGoblin()
        self.countActions(SECOND)
        self.assertEqual(self.actions[goblin], 4)

    def test_a_faster_unit_acts_more_often(self):
        rat = self.putGoblin(speed=enemies.FAST)  # every 200 ms
        self.countActions(SECOND)
        self.assertEqual(self.actions[rat], 5)

    def test_a_unit_with_no_speed_never_acts(self):
        grub = self.putGoblin(speed=0)
        self.countActions(SECOND)
        self.assertNotIn(grub, self.actions)

    def test_units_keep_their_own_pace_whatever_the_frames_are(self):
        goblin = self.putGoblin()
        for _ in range(60):  # a second of 60 fps frames
            self.countActions(SECOND // 60)
        self.countActions(SECOND - 60 * (SECOND // 60))
        self.assertEqual(self.actions[goblin], 4)


class WorldClockTests(RealTimeTest):
    def test_the_world_takes_a_turn_every_quarter_second(self):
        self.game.turnCount = 0
        realtime.advance(self.game, SECOND)
        self.assertEqual(self.game.turnCount, 4)

    def test_time_runs_with_windows_open_but_stops_to_pause(self):
        self.game.openWindow("inventory")
        self.assertTrue(realtime.isRunning(self.game))
        self.game.pausePage = "journal"
        self.assertFalse(realtime.isRunning(self.game))
        self.game.pausePage = None
        self.game.console.open = True
        self.assertFalse(realtime.isRunning(self.game))

    def test_the_clock_is_saved_with_the_game(self):
        realtime.advance(self.game, 1234)
        self.game.spendActions(1)
        saveFile = os.path.join(tempfile.mkdtemp(), "save.pkl")
        self.game.saveGame(saveFile)
        clock = (self.game.gameTime, self.game.nextStep, self.game.nextWorldTick, self.game.playerReadyAt)
        realtime.start(self.game)
        self.assertTrue(self.game.loadGame(saveFile))
        self.assertEqual((self.game.gameTime, self.game.nextStep, self.game.nextWorldTick, self.game.playerReadyAt), clock)


class PlayerClockTests(RealTimeTest):
    def test_an_action_keeps_you_busy_for_a_quarter_second(self):
        self.game.spendActions(1)
        self.assertFalse(realtime.playerReady(self.game))
        realtime.advance(self.game, realtime.ACTION_MS - 1)
        self.assertFalse(realtime.playerReady(self.game))
        realtime.advance(self.game, 1)
        self.assertTrue(realtime.playerReady(self.game))

    def test_more_speed_means_quicker_actions(self):
        self.game.player.equipment["Gloves"] = relics.make("lightning_vambraces")
        self.game.spendActions(1)
        self.assertAlmostEqual(self.game.playerReadyAt - self.game.gameTime,
                               realtime.ACTION_MS / self.game.player.getSpeed())
        self.assertLess(self.game.playerReadyAt - self.game.gameTime, realtime.ACTION_MS)

    def test_a_key_pressed_while_busy_happens_once_you_are_ready(self):
        here = standInOpenFloor(self.game, facing=LEFT)
        self.game.spendActions(1)
        keyDown(self.game, self.game.settings.hotkeys["move_left"])
        self.assertEqual(self.game.playerPositionFlat, here, "still busy")
        realtime.advance(self.game, realtime.ACTION_MS)
        self.game.playQueuedKey()
        self.assertEqual(self.game.playerPositionFlat, here - 1)

    def test_letting_go_of_a_held_key_stops_it_at_once(self):
        here = standInOpenFloor(self.game, facing=LEFT)
        up = self.game.settings.hotkeys["move_up"]
        held = pygame.event.Event(pygame.KEYDOWN, key=up, mod=0)
        self.game.keysHeld.add(up)  # (held down since before your last step)
        self.game.spendActions(1)  # (busy with the last step)
        self.game.onKeyDown(held)  # the key repeating while held: queued for when you're ready
        self.assertIsNotNone(self.game.queuedKey)
        self.game.onKeyUp(pygame.event.Event(pygame.KEYUP, key=up, mod=0))
        self.assertIsNone(self.game.queuedKey, "no extra step after you let go")
        keyDown(self.game, self.game.settings.hotkeys["move_left"])
        realtime.advance(self.game, realtime.ACTION_MS)
        self.game.playQueuedKey()
        self.assertEqual(self.game.playerPositionFlat, here - 1, "the step you pressed next comes straight after")

    def test_a_held_key_is_dropped_if_you_pause_meanwhile(self):
        here = standInOpenFloor(self.game, facing=LEFT)
        self.game.spendActions(1)
        keyDown(self.game, self.game.settings.hotkeys["move_left"])
        realtime.advance(self.game, realtime.ACTION_MS)
        self.game.pausePage = "journal"
        self.game.playQueuedKey()
        self.assertEqual(self.game.playerPositionFlat, here)
        self.assertIsNone(self.game.queuedKey)


class FreeKeysTests(RealTimeTest):
    """Keys that cost nothing happen at once, even while you're busy with an action. Only keys that spend an action
    wait."""

    def setUp(self):
        super().setUp()
        self.here = standInOpenFloor(self.game, facing=LEFT)
        self.game.spendActions(1)  # (busy: you just stepped)

    def test_tapping_tab_while_busy_switches_windows_and_does_not_stick(self):
        self.game.openWindow("inventory")
        self.game.focus = "map"
        keyDown(self.game, self.game.settings.hotkeys["cycle"])
        self.assertEqual(self.game.focus, "inventory", "at once")
        self.assertFalse(self.game.cycleHeld, "let go: Tab isn't stuck down")
        self.game.focus = "map"
        realtime.advance(self.game, realtime.ACTION_MS)
        self.game.playQueuedKey()
        keyDown(self.game, self.game.settings.hotkeys["move_left"])
        self.assertEqual(self.game.playerPositionFlat, self.here - 1, "the next direction moves you")

    def test_a_window_hotkey_opens_at_once_and_keeps_your_held_step(self):
        keyDown(self.game, self.game.settings.hotkeys["move_left"])
        keyDown(self.game, self.game.settings.hotkeys["inventory"])
        self.assertIn("inventory", self.game.openWindows)
        self.game.focus = "map"
        realtime.advance(self.game, realtime.ACTION_MS)
        self.game.playQueuedKey()
        self.assertEqual(self.game.playerPositionFlat, self.here - 1, "the step still happens")

    def test_moving_through_a_window_list_is_at_once(self):
        with mock.patch.object(self.game, "moveSelection") as moveSelection:
            self.game.focus = "inventory"
            keyDown(self.game, self.game.settings.hotkeys["move_down"])
        moveSelection.assert_called_once()
        self.assertIsNone(self.game.queuedKey)

    def test_turning_in_place_is_at_once(self):
        self.game.rotate = True
        keyDown(self.game, self.game.settings.hotkeys["move_up"])
        self.assertIsNone(self.game.queuedKey)
        self.assertEqual(self.game.playerPositionFlat, self.here)

    def test_stepping_interacting_and_waiting_wait_for_you(self):
        for action in ("move_left", "interact", "wait"):
            with self.subTest(action):
                self.game.queuedKey = None
                keyDown(self.game, self.game.settings.hotkeys[action])
                self.assertIsNotNone(self.game.queuedKey)

    def test_a_throw_waits_for_you_but_aiming_does_not(self):
        enter = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0)
        aimLeft = pygame.event.Event(pygame.KEYDOWN, key=self.game.settings.hotkeys["move_left"], mod=0)
        self.assertTrue(self.game.spendsAction(enter, aiming=True))
        self.assertFalse(self.game.spendsAction(aimLeft, aiming=True))

    def test_a_held_throw_is_dropped_if_you_stopped_aiming(self):
        self.game.queuedKey = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0)
        self.game.queuedWhileAiming = True
        realtime.advance(self.game, realtime.ACTION_MS)
        with mock.patch.object(self.game, "onPlayKey") as onPlayKey:
            self.game.playQueuedKey()
        onPlayKey.assert_not_called()
        self.assertIsNone(self.game.queuedKey)


class HoldingInteractTests(RealTimeTest):
    """Holding interact keeps swinging at what you face, once each time you're ready. You can walk and turn while
    holding it: it skips what isn't worth a swing and picks up again at the next wall or enemy."""

    def setUp(self):
        super().setUp()
        self.here = standInOpenFloor(self.game, facing=LEFT)
        self.putWall(self.here - 1)
        self.interactKey = self.game.settings.hotkeys["interact"]
        self.swings = []  # the tile each swing was at
        self.game.onInteract = lambda forceAttack=False: (self.swings.append(self.game.PlayerLookPosition),
                                                          setattr(self.game, "enemyMove", True))

    def putWall(self, spot):
        self.game.grid[spot] = [WALL, 1, wall.StoneWall()]

    def frame(self):
        """One frame of the game's loop: a held key used again, your action spent, time passing."""
        self.game.playQueuedKey()
        self.game.repeatHeldInteract()
        if self.game.enemyMove:
            self.game.spendActions(1)
            self.game.enemyMove = False
        realtime.advance(self.game, SECOND // 60)

    def frames(self, count):
        for _ in range(count):
            self.frame()

    def holdInteract(self, modifierKeys=0):
        self.game.onKeyDown(pygame.event.Event(pygame.KEYDOWN, key=self.interactKey, mod=modifierKeys))

    def step(self, action):
        """Press a direction (and let go), then let the step happen."""
        keyDown(self.game, self.game.settings.hotkeys[action])
        self.frames(20)

    def test_holding_it_swings_each_time_you_are_ready(self):
        self.holdInteract()
        self.frames(60)  # a second
        self.assertEqual(len(self.swings), 4)

    def test_letting_go_stops_it(self):
        self.holdInteract()
        self.frame()
        self.game.onKeyUp(pygame.event.Event(pygame.KEYUP, key=self.interactKey, mod=0))
        self.frames(60)
        self.assertEqual(len(self.swings), 1)

    def test_the_keyboards_own_repeats_add_no_extra_swings(self):
        self.holdInteract()
        for frameNumber in range(60):
            if frameNumber % 5 == 0:
                self.holdInteract()  # (a repeat: the key is still down)
            self.frame()
        self.assertEqual(len(self.swings), 4)

    def test_tapping_it_fast_swings_once_each_time_you_are_ready(self):
        for frameNumber in range(60):  # a second, tapping it every 6 frames (a press waiting meets a new press)
            if frameNumber % 6 == 0:
                keyDown(self.game, self.interactKey)
            self.frame()
            self.assertLessEqual(len(self.swings), frameNumber // 15 + 1, "never two swings in one action's time")
        self.assertEqual(len(self.swings), 4)

    def test_two_presses_in_one_frame_are_one_swing_now_and_one_after(self):
        keyDown(self.game, self.interactKey)
        keyDown(self.game, self.interactKey)
        self.frame()
        self.assertEqual(len(self.swings), 1)
        self.frames(20)  # (past the quarter second your swing takes)
        self.assertEqual(len(self.swings), 2)

    def test_you_can_walk_while_holding_it_and_it_picks_up_at_the_next_wall(self):
        below = self.here + self.game.rowLength
        self.game.grid[below] = [FLOOR, 1]
        self.putWall(below + self.game.rowLength)
        self.holdInteract()
        self.frame()
        self.step("move_down")  # turn to face down
        self.step("move_down")  # and step down, still holding it
        self.assertEqual(self.game.playerPositionFlat, below, "you walked")
        swingsBefore = len(self.swings)
        self.frames(40)
        self.assertGreater(len(self.swings), swingsBefore)
        self.assertEqual(self.swings[-1], below + self.game.rowLength, "swinging at the wall you now face")

    def test_held_it_skips_bare_floor_so_walking_is_not_slowed(self):
        self.game.grid[self.here - 1] = [FLOOR, 1]
        self.holdInteract()
        swingsAfterPress = len(self.swings)  # (the first press is used, whatever you face)
        self.frames(60)
        self.assertEqual(len(self.swings), swingsAfterPress)

    def test_held_it_does_not_keep_reopening_a_shop(self):
        trader = mock.Mock()
        self.game.grid[self.here - 1] = [ENEMY, 1, trader]
        with mock.patch.object(gamemanager.cityshops, "isTrader", return_value=True):
            self.holdInteract()
            self.frames(60)
        self.assertEqual(len(self.swings), 1, "only the press itself")

    def test_held_ctrl_keeps_digging_the_floor(self):
        self.game.grid[self.here - 1] = [FLOOR, 1]
        with mock.patch.object(self.game, "interactHere", side_effect=lambda: setattr(self.game, "enemyMove", True)) as dig:
            self.holdInteract(pygame.KMOD_LCTRL)
            self.frames(60)
        self.assertEqual(dig.call_count, 4)

    def test_without_holding_it_a_direction_still_steps(self):
        self.game.grid[self.here - 1] = [FLOOR, 1]
        keyDown(self.game, self.interactKey)
        self.frame()
        realtime.advance(self.game, realtime.ACTION_MS)
        keyDown(self.game, self.game.settings.hotkeys["move_left"])
        self.assertEqual(self.game.playerPositionFlat, self.here - 1)


class HoldingAMoveKeyTests(RealTimeTest):
    def test_you_are_drawn_on_every_frame_while_walking(self):
        """Holding a direction: every step after the first comes from a queued key. You're on the map in every
        frame drawn, never missing from it for a frame (which made your sprite flicker)."""
        here = standInOpenFloor(self.game, facing=LEFT)
        for spot in range(here - 6, here):
            self.game.grid[spot] = [0, 1]
        moveKey = self.game.settings.hotkeys["move_left"]
        missingFrames = []
        game = self.game

        class Clock:
            frames = 0

            def tick(self, fps):
                self.frames += 1
                if self.frames % 6 == 1:  # the held key repeating
                    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=moveKey, mod=0))
                if self.frames >= 60:
                    game.running = False
                return SECOND // 60

        realDraw = game.draw

        def draw(*args, **kwargs):
            if game.grid[game.playerPositionFlat][0] != 1:
                missingFrames.append(game.playerPositionFlat)
            realDraw(*args, **kwargs)

        game.clock = Clock()
        game.keysHeld.add(moveKey)  # (held down)
        with mock.patch.object(game, "draw", side_effect=draw):
            game.RunGame()
        self.assertLess(game.playerPositionFlat, here - 2, "you walked")
        self.assertEqual(missingFrames, [])


class CraftingTests(RealTimeTest):
    def startCraft(self):
        recipe = recipes.RECIPES_BY_ID["rope"]
        self.game.player.addMaterial("fibrous_cloth", recipes.ROPE_CLOTH)
        self.game.crafting = {"recipe": recipe, "times": 1, "done": 0, "turn": 0,
                              "health": self.game.player.getCurrentHealth(),
                              "next": self.game.gameTime + gamemanager.CRAFT_TURN_MS}
        return recipe

    def test_a_crafting_turn_takes_a_second(self):
        self.assertEqual(gamemanager.CRAFT_TURN_MS, SECOND)
        recipe = self.startCraft()
        realtime.advance(self.game, recipe.turns * SECOND - realtime.ACTION_MS)
        self.assertIsNotNone(self.game.crafting, "not done yet")
        realtime.advance(self.game, realtime.ACTION_MS)
        self.assertIsNone(self.game.crafting)
        self.assertEqual(self.game.player.materials.get("rope"), 1)

    def test_a_longer_recipe_takes_a_second_a_turn(self):
        recipe = recipes.RECIPES_BY_ID["stone_pick"]  # (2 turns)
        self.game.crafting = {"recipe": recipe, "times": 1, "done": 0, "turn": 0,
                              "health": self.game.player.getCurrentHealth(),
                              "next": self.game.gameTime + gamemanager.CRAFT_TURN_MS}
        realtime.advance(self.game, SECOND)
        self.assertEqual(self.game.crafting["turn"], 1)
        realtime.advance(self.game, SECOND - realtime.ACTION_MS)
        self.assertEqual(self.game.crafting["turn"], 1, "the second turn isn't done yet")

    def test_getting_hurt_stops_the_craft(self):
        self.startCraft()
        self.game.player.damageTaken += 1
        realtime.advance(self.game, realtime.ACTION_MS)
        self.assertIsNone(self.game.crafting)
        self.assertIsNone(self.game.player.materials.get("rope"))


if __name__ == "__main__":
    unittest.main()
