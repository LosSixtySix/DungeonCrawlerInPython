"""The developer console (~): typing commands into a real game and reading what it writes back."""
import unittest

import tests  # noqa: F401
from tests import support
from cruel.core import devconsole


class ConsoleTestCase(unittest.TestCase):
    """A fresh game on the first floor, with helpers to type a command and read the new log lines."""

    def setUp(self):
        self.game = support.newGame()
        self.console = self.game.console

    def type(self, command):
        """Types command and presses Enter. Returns the (style, text) lines it added."""
        linesBefore = len(self.console.log)
        self.console.text = command
        self.console.submit()
        return self.console.log[linesBefore:]

    def assertLastLineIs(self, newLines, style):
        self.assertTrue(newLines, "the command wrote nothing")
        self.assertEqual(newLines[-1][0], style, newLines)


class CommandBasicsTests(ConsoleTestCase):
    """Help, unknown commands, aliases and clearing."""

    def test_help_lists_every_command(self):
        helpLines = self.type("/help")
        self.assertEqual(helpLines[0], ("input", "> /help"))
        helpText = "\n".join(text for _, text in helpLines)
        for _, usage, _ in self.console.commands.values():
            self.assertIn(usage, helpText)

    def test_an_unknown_command_writes_an_error(self):
        newLines = self.type("/fly")
        self.assertLastLineIs(newLines, "error")
        self.assertIn("fly", newLines[-1][1])

    def test_commands_work_without_the_slash_and_through_aliases(self):
        goldBefore = self.game.player.gold
        self.type("additem gold 5")
        self.assertEqual(self.game.player.gold, goldBefore + 5)

    def test_clear_empties_the_log(self):
        self.type("/help")
        self.type("/clear")
        self.assertEqual(self.console.log, [])

    def test_typed_commands_are_remembered_once(self):
        self.type("/help")
        self.type("/help")
        self.assertEqual(self.console.history, ["/help"])


class GiveTests(ConsoleTestCase):
    """/give: gold, materials, gear and relics."""

    def test_giving_gold_adds_it(self):
        goldBefore = self.game.player.gold
        self.assertLastLineIs(self.type("/give gold 25"), "good")
        self.assertEqual(self.game.player.gold, goldBefore + 25)

    def test_giving_a_material_puts_it_in_the_pouch(self):
        self.assertLastLineIs(self.type("/give wood 3"), "good")
        self.assertEqual(self.game.player.materials.get("wood"), 3)

    def test_giving_gear_puts_it_in_the_inventory(self):
        inventoryBefore = len(self.game.player.inventory)
        self.assertLastLineIs(self.type("/give stone_pick"), "good")
        self.assertEqual(len(self.game.player.inventory), inventoryBefore + 1)

    def test_giving_a_relic_puts_it_in_the_inventory(self):
        inventoryBefore = len(self.game.player.inventory)
        self.assertLastLineIs(self.type("/give lantern"), "good")
        self.assertEqual(len(self.game.player.inventory), inventoryBefore + 1)

    def test_an_unknown_item_or_bad_amount_is_an_error_and_gives_nothing(self):
        goldBefore = self.game.player.gold
        for badCommand in ("/give", "/give dragon_egg", "/give gold lots", "/give gold 0"):
            with self.subTest(badCommand=badCommand):
                self.assertLastLineIs(self.type(badCommand), "error")
        self.assertEqual(self.game.player.gold, goldBefore)

    def test_every_catalog_item_can_be_made(self):
        for itemId, (_, _, kind) in devconsole.itemCatalog().items():
            if kind in ("relic", "recipe"):
                with self.subTest(itemId=itemId):
                    self.assertIsNotNone(self.console.makeItem(itemId, kind))


class ToggleTests(ConsoleTestCase):
    """/peaceful, /reveal and /play switches."""

    def test_peaceful_toggles_and_takes_on_or_off(self):
        self.assertFalse(self.game.peaceful)
        self.type("/peaceful")
        self.assertTrue(self.game.peaceful)
        self.type("/peaceful off")
        self.assertFalse(self.game.peaceful)
        self.type("/aggro on")
        self.assertTrue(self.game.peaceful)
        self.assertLastLineIs(self.type("/peaceful maybe"), "error")

    def test_reveal_turns_the_whole_floor_visible(self):
        self.type("/reveal on")
        self.assertTrue(self.game.revealMap)
        self.type("/reveal off")
        self.assertFalse(self.game.revealMap)

    def test_play_starts_and_stops_watching(self):
        self.type("/play 40")
        self.assertEqual(self.game.autoPlay["ms"], 40)
        self.type("/play off")
        self.assertIsNone(self.game.autoPlay)
        self.assertLastLineIs(self.type("/play fast"), "error")


class FloorCommandTests(ConsoleTestCase):
    """/patience, /orefloor, /event and /enemy."""

    def test_patience_on_the_center_tile_drops_you_to_an_ore_floor(self):
        self.assertEqual(self.game.playerPositionFlat, self.game.centerTile())
        damageBefore = self.game.player.damageTaken
        self.assertLastLineIs(self.type("/patience"), "good")
        self.assertEqual(self.game.level, 1)
        self.assertGreater(self.game.player.damageTaken, damageBefore)

    def test_patience_off_the_center_tile_is_an_error(self):
        support.placePlayer(self.game, support.openTile(self.game, avoid=(self.game.centerTile(),)))
        self.assertLastLineIs(self.type("/patience"), "error")
        self.assertEqual(self.game.level, 0)

    def test_patience_below_the_first_floor_is_an_error(self):
        self.game.goToNewLevel()
        self.assertLastLineIs(self.type("/patience"), "error")

    def test_orefloor_sets_the_next_floor(self):
        oreFloorId, oreFloorName = next(iter(devconsole.oreFloorIds().items()))
        self.type(f"/orefloor {oreFloorId} mother")
        self.assertEqual(self.game.forcedOreFloor, (oreFloorName, True))

    def test_an_unknown_orefloor_is_an_error(self):
        newLines = self.type("/orefloor cheese")
        self.assertIn("error", [style for style, _ in newLines])
        self.assertIsNone(self.game.forcedOreFloor)

    def test_event_starts_a_floor_event_now(self):
        eventId = next(iter(devconsole.events.EVENTS))
        self.assertLastLineIs(self.type(f"/event {eventId}"), "good")
        self.assertEqual(self.game.floorEvents[self.game.level], {"id": eventId, "turnsLeft": 0, "active": True})

    def test_enemy_lists_every_kind_of_enemy(self):
        enemyText = "\n".join(text for _, text in self.type("/enemies"))
        for enemyId in devconsole.enemyCatalog():
            self.assertIn(enemyId, enemyText)


class SpawnTests(ConsoleTestCase):
    """/spawn puts enemies on the nearest free spaces to you."""

    def surroundWithWalls(self, radius=4):
        """Stands you in the middle of the floor with walls all round you, radius tiles out each way."""
        rowLength = self.game.rowLength
        middle = self.game.centerTile()
        support.placePlayer(self.game, middle)
        for rowOffset in range(-radius, radius + 1):
            for columnOffset in range(-radius, radius + 1):
                spot = middle + rowOffset * rowLength + columnOffset
                if spot != middle:
                    self.game.grid[spot] = [2, 1, devconsole.wall.Wall()]
                    self.game.EnemyPositions.discard(spot)
        return middle

    def enemyAt(self, spot):
        tile = self.game.grid[spot]
        return tile[2] if tile[0] == 5 else None

    def test_an_enemy_appears_on_the_free_space_beside_you(self):
        middle = self.surroundWithWalls()
        self.game.grid[middle + 1] = [0, 1]
        self.assertLastLineIs(self.type("/spawn goblin"), "good")
        self.assertEqual(self.enemyAt(middle + 1).name, "Goblin")
        self.assertIn(middle + 1, self.game.EnemyPositions)

    def test_several_fill_the_nearest_spaces_you_could_walk_to(self):
        """A corridor to your right, and a space closer as the crow flies but behind a wall: the corridor fills
        first, nearest space first."""
        middle = self.surroundWithWalls()
        corridor = [middle + 1, middle + 2, middle + 3]
        behindWall = middle - 2 * self.game.rowLength
        for spot in corridor + [behindWall]:
            self.game.grid[spot] = [0, 1]
        self.assertLastLineIs(self.type("/spawn dire_rat 3"), "good")
        for spot in corridor:
            self.assertEqual(self.enemyAt(spot).name, "Dire Rat")
        self.assertIsNone(self.enemyAt(behindWall))

    def test_a_space_with_something_on_it_is_passed_over(self):
        middle = self.surroundWithWalls()
        self.game.grid[middle + 1] = [3, 1, []]
        self.game.grid[middle + 2] = [0, 1]
        self.type("/spawn goblin")
        self.assertIsNone(self.enemyAt(middle + 1))
        self.assertEqual(self.enemyAt(middle + 2).name, "Goblin")

    def test_a_giant_gets_the_nearest_space_its_whole_body_fits(self):
        middle = self.surroundWithWalls()
        rowLength = self.game.rowLength
        room = [middle + rowOffset * rowLength + columnOffset for rowOffset in range(-2, 3) for columnOffset in range(1, 4)]
        for spot in room:
            self.game.grid[spot] = [0, 1]
        self.game.grid[middle + 1] = [0, 1]
        self.assertLastLineIs(self.type("/spawn fire_giant"), "good")
        giant = self.enemyAt(middle + 1)
        self.assertEqual(giant.name, "Fire Giant")
        self.assertIn(giant.anchor, self.game.EnemyPositions)
        for spot in self.game.footprint(giant.anchor, giant.size):
            self.assertIs(self.enemyAt(spot), giant)

    def test_walled_in_it_lands_on_the_nearest_free_space_as_the_crow_flies(self):
        middle = self.surroundWithWalls()
        rowLength = self.game.rowLength
        near, far = middle - 5 * rowLength, middle + 7
        for spot in (near, far):
            self.game.grid[spot] = [0, 1]
        self.assertLastLineIs(self.type("/spawn goblin"), "good")
        self.assertEqual(self.enemyAt(near).name, "Goblin")
        self.assertIsNone(self.enemyAt(far))

    def test_with_no_room_on_the_floor_nothing_spawns(self):
        for spot, tile in self.game.grid.items():
            if tile[0] == 0 and spot != self.game.playerPositionFlat:
                self.game.grid[spot] = [2, tile[1], devconsole.wall.Wall()]
        enemiesBefore = set(self.game.EnemyPositions)
        self.assertLastLineIs(self.type("/spawn goblin"), "error")
        self.assertEqual(set(self.game.EnemyPositions), enemiesBefore)

    def test_an_unknown_enemy_or_bad_amount_is_an_error(self):
        enemiesBefore = set(self.game.EnemyPositions)
        self.assertLastLineIs(self.type("/spawn dragon"), "error")
        self.assertLastLineIs(self.type("/spawn goblin none"), "error")
        self.assertLastLineIs(self.type("/spawn"), "error")
        self.assertEqual(set(self.game.EnemyPositions), enemiesBefore)

    def test_every_kind_of_enemy_can_be_spawned(self):
        for enemyId in devconsole.enemyCatalog():
            with self.subTest(enemy=enemyId):
                self.game = support.newGame()
                self.console = self.game.console
                self.assertLastLineIs(self.type(f"/spawn {enemyId}"), "good")


class AutofillTests(ConsoleTestCase):
    """Tab completion of commands and /give item ids."""

    def test_tab_completes_a_command(self):
        self.console.text = "/pat"
        self.console.autofill()
        self.assertEqual(self.console.text, "/patience ")

    def test_tab_completes_an_enemy_id_after_spawn(self):
        self.console.text = "/spawn fire_gi"
        self.console.autofill()
        self.assertEqual(self.console.text, "/spawn fire_giant ")

    def test_tab_completes_an_item_id_from_part_of_its_name(self):
        self.console.text = "/give stone_pi"
        self.console.autofill()
        self.assertEqual(self.console.text, "/give stone_pick ")


if __name__ == "__main__":
    unittest.main()
