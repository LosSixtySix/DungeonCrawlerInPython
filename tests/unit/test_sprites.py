"""The pixel-art sprites: the 10x10 pictures, their palettes, turning them to face a way, and building every
picture for a floor theme."""
import unittest

import pygame

from cruel.graphics import sprites
from cruel.world import plants
from cruel.world import themes

LEFT, RIGHT, UP, DOWN = 0, 1, 2, 3


def everyMapPicture():
    """(name, rows, palette) for every one-tile picture that has a fixed palette."""
    pictures = [("Chest", sprites.CHEST, None), ("Moonbeam", sprites.MOONBEAM, None),
                ("Glowrock", sprites.GLOWROCK, sprites.GLOWROCK_COLORS), ("Spawner", sprites.SPAWNER, sprites.SPAWNER_COLORS),
                ("Camp Chest", sprites.CAMP_CHEST, None), ("Sprout", sprites.SPROUT, None),
                ("Young Plant", sprites.YOUNG_PLANT, None), ("Seed Pods", sprites.SEED_PODS, sprites.SEED_POD_COLORS)]
    pictures += [(name, rows, palette) for name, (rows, palette) in sprites.ENEMY_SPRITES.items()]
    pictures += [(name, rows, palette) for name, (rows, palette) in sprites.STATION_SPRITES.items()]
    pictures += [(f"Pile {number}", rows, None) for number, (rows, _) in enumerate(sprites.PILE_SPRITES)]
    pictures += [(f"Pit {number}", rows, None) for number, rows in enumerate(sprites.PIT_STYLES)]
    pictures += [(f"Bonfire {number}", rows, sprites.BONFIRE_COLORS) for number, rows in enumerate(sprites.BONFIRE)]
    pictures += [(kind, rows, None) for kind, rows in sprites.PLANT_SPRITES.items()]
    pictures += [(f"Pitch Bolt {number}", rows, sprites.PITCH_BOLT_COLORS) for number, rows in enumerate(sprites.PITCH_BOLT_FLIGHT)]
    pictures += [(f"{unit} body {pose}", rows, sprites.BODY_COLORS[unit])
                 for unit, poses in sprites.BODY_SPRITES.items() for pose, rows in poses.items()]
    pictures += [(f"Pitch Hit {number}", rows, sprites.PITCH_BOLT_COLORS) for number, rows in enumerate(sprites.PITCH_BOLT_HIT)]
    pictures += [(f"Arrow {frame} {direction}", sprites.arrowRows(frame, direction), sprites.ARROW_COLORS)
                 for frame in sprites.ARROW_FRAMES for direction in range(8)]
    return pictures


class PictureShapeTests(unittest.TestCase):
    """Every picture is a 10x10 grid, and every letter in it has a color."""

    def test_every_map_picture_is_ten_by_ten(self):
        for name, rows, _ in everyMapPicture():
            with self.subTest(picture=name):
                self.assertEqual(len(rows), 10)
                for row in rows:
                    self.assertEqual(len(row), 10)

    def test_every_letter_in_a_fixed_palette_picture_has_a_color(self):
        paletteRoles = set(sprites.enemyRoles(themes.randomTheme("Mixed").colors, {}))
        for name, rows, palette in everyMapPicture():
            if palette is None:
                continue
            with self.subTest(picture=name):
                letters = {letter for row in rows for letter in row} - {"."}
                self.assertLessEqual(letters, set(palette) | paletteRoles)

    def test_the_fire_giant_is_twenty_by_twenty(self):
        self.assertEqual(len(sprites.FIRE_GIANT), 20)
        self.assertTrue(all(len(row) == 20 for row in sprites.FIRE_GIANT))


class CauldronTests(unittest.TestCase):
    """The cauldron is drawn from above: the brew inside its rim, the coals glowing out past it on every side."""

    def test_the_fire_shows_on_every_side(self):
        fire = set("fF")
        self.assertTrue(fire & set(sprites.CAULDRON[0]), "top")
        self.assertTrue(fire & set(sprites.CAULDRON[-1]), "bottom")
        self.assertTrue(fire & {row[0] for row in sprites.CAULDRON}, "left")
        self.assertTrue(fire & {row[-1] for row in sprites.CAULDRON}, "right")

    def test_the_brew_is_inside_the_rim(self):
        for number, row in enumerate(sprites.CAULDRON):
            for column, letter in enumerate(row):
                if letter in "gGw":
                    self.assertIn(row[column - 1], "gGwiI", (number, column))
                    self.assertIn(row[column + 1], "gGwiI", (number, column))
                    self.assertIn(sprites.CAULDRON[number - 1][column], "gGwiI", (number, column))
                    self.assertIn(sprites.CAULDRON[number + 1][column], "gGwiI", (number, column))

    def test_it_has_a_bubble(self):
        self.assertIn("w", "".join(sprites.CAULDRON))


class AnvilTests(unittest.TestCase):
    """The anvil is drawn from above, like everything on the map: its face on a round stump, not its side."""

    def test_the_stump_shows_above_and_below_the_face(self):
        self.assertIn("n", sprites.ANVIL[0] + sprites.ANVIL[1], "stump past the top of the face")
        self.assertIn("n", sprites.ANVIL[-2] + sprites.ANVIL[-1], "stump past the bottom of the face")

    def test_the_horn_points_out_of_the_middle_of_the_left_side(self):
        leftColumn = [row[0] for row in sprites.ANVIL]
        tipRows = [number for number, letter in enumerate(leftColumn) if letter != "."]
        self.assertEqual(tipRows, [4], "only the horn's tip reaches the left edge")
        self.assertIn(sprites.ANVIL[4][1], "iI", "metal just inside the tip")

    def test_the_hardy_hole_is_in_the_face(self):
        faceRow = sprites.ANVIL[4]
        hole = faceRow.index("h")
        self.assertIn(faceRow[hole - 1], "iI")
        self.assertIn(faceRow[hole + 1], "iI")


class TurningTests(unittest.TestCase):
    """Rotating pictures so the player and enemies face the way they're going."""

    def test_four_quarter_turns_come_back_to_the_start(self):
        self.assertEqual(sprites.rotateClockwise(sprites.GOBLIN, 4), sprites.GOBLIN)

    def test_one_quarter_turn_moves_the_top_row_to_the_right_column(self):
        rows = ["ab", "cd"]
        self.assertEqual(sprites.rotateClockwise(rows, 1), ["ca", "db"])
        self.assertEqual(sprites.rotateClockwise(rows, 0), rows)

    def test_an_enemy_facing_its_drawn_way_is_not_turned(self):
        goblinRows = sprites.ENEMY_SPRITES["Goblin"][0]
        self.assertEqual(sprites.baseFacing("Goblin"), DOWN)
        self.assertEqual(sprites.facingRows(goblinRows, "Goblin", DOWN), goblinRows)
        self.assertNotEqual(sprites.facingRows(goblinRows, "Goblin", UP), goblinRows)

    def test_facing_up_is_a_half_turn_from_facing_down(self):
        goblinRows = sprites.ENEMY_SPRITES["Goblin"][0]
        self.assertEqual(sprites.facingRows(goblinRows, "Goblin", UP), sprites.rotateClockwise(goblinRows, 2))

    def test_organizers_are_round_and_never_turn(self):
        self.assertFalse(sprites.turns("Spiral Organizer"))
        organizerRows = sprites.organizerPicture(next(iter(sprites.ORGANIZER_EMBLEMS.values())))
        self.assertEqual(sprites.facingRows(organizerRows, "Spiral Organizer", LEFT), organizerRows)


class SurfaceTests(unittest.TestCase):
    """Turning pictures into pygame Surfaces."""

    def setUp(self):
        self.theme = themes.randomTheme("Mixed")

    def test_a_surface_is_scaled_to_the_tile_size(self):
        chestPalette = sprites.chestRoles(self.theme.colors, *sprites.CURSED_CHEST_COLOR)
        for tileSize in (10, 14, 20):
            surface = sprites.makeSurface(sprites.CHEST, chestPalette, tileSize)
            self.assertEqual(surface.get_size(), (tileSize, tileSize))

    def test_dots_are_left_transparent(self):
        rows = ["." * 10] * 9 + ["a" * 10]
        surface = sprites.makeSurface(rows, {"a": (255, 0, 0)}, 10)
        self.assertEqual(surface.get_at((0, 0)).a, 0)
        self.assertEqual(tuple(surface.get_at((0, 9))), (255, 0, 0, 255))

    def test_a_shadow_falls_down_and_to_the_right(self):
        rows = ["a" + "." * 9] + ["." * 10] * 9
        surface = sprites.makeShadowed(rows, {"a": (255, 0, 0)}, 10)
        self.assertEqual(tuple(surface.get_at((0, 0))), (255, 0, 0, 255))
        shadow = surface.get_at((1, 1))
        self.assertEqual((shadow.r, shadow.g, shadow.b), (0, 0, 0))
        self.assertGreater(shadow.a, 0)

    def test_the_player_is_the_torchbearer_picture_shrunk_to_a_tile(self):
        for tileSize in (10, 12):
            for facing in sprites.PLAYER_TURNS:
                with self.subTest(tileSize=tileSize, facing=facing):
                    self.assertEqual(sprites.makePlayer(facing, tileSize).get_size(), (tileSize, tileSize))

    def test_the_player_picture_fills_the_tile_across_and_sits_in_the_middle(self):
        drawn = sprites.shrinkToTile(pygame.image.load(sprites.paths.resourcePath(sprites.PLAYER_PICTURE)), 10).get_bounding_rect()
        self.assertEqual(drawn.width, 10)
        spaceAbove, spaceBelow = drawn.top, 10 - drawn.bottom
        self.assertLessEqual(abs(spaceAbove - spaceBelow), 1)

    def test_shrinking_keeps_edges_crisp(self):
        player = sprites.shrinkToTile(pygame.image.load(sprites.paths.resourcePath(sprites.PLAYER_PICTURE)), 10)
        alphas = {player.get_at((pixelX, pixelY)).a for pixelX in range(10) for pixelY in range(10)}
        self.assertEqual(alphas, {0, 255})

    def test_shrinking_keeps_a_solid_color(self):
        picture = pygame.Surface((40, 20), pygame.SRCALPHA)
        picture.fill((200, 40, 60, 255), pygame.Rect(10, 5, 20, 10))
        tile = sprites.shrinkToTile(picture, 10)
        self.assertEqual(tuple(tile.get_at((5, 5))), (200, 40, 60, 255))
        self.assertEqual(tile.get_bounding_rect(), pygame.Rect(0, 2, 10, 5))

    def test_the_torch_flame_points_the_way_the_player_faces(self):
        def flameSpot(picture):  # the brightest pixel is the flame's core
            return max(((pixelX, pixelY) for pixelX in range(10) for pixelY in range(10)),
                       key=lambda spot: sum(tuple(picture.get_at(spot))[:3]))
        flameX, flameY = flameSpot(sprites.makePlayer(UP, 10))
        self.assertLess(flameY, 5)
        flameX, flameY = flameSpot(sprites.makePlayer(RIGHT, 10))
        self.assertGreaterEqual(flameX, 5)
        flameX, flameY = flameSpot(sprites.makePlayer(DOWN, 10))
        self.assertGreaterEqual(flameY, 5)
        flameX, flameY = flameSpot(sprites.makePlayer(LEFT, 10))
        self.assertLess(flameX, 5)

    def test_the_player_has_every_walk_frame_for_every_facing(self):
        for facing in sprites.PLAYER_TURNS:
            frames = sprites.makePlayerWalk(facing, 10)
            with self.subTest(facing=facing):
                self.assertEqual(len(frames), sprites.WALK_FRAMES)
                for frame in frames:
                    self.assertEqual(frame.get_size(), (10, 10))

    def test_the_walk_frames_are_the_sheet_s_frames_in_order(self):
        standing, frames, _ = sprites.playerPictures()
        self.assertEqual(len(frames), sprites.WALK_FRAMES)
        for frame in frames:
            self.assertEqual(frame.get_size(), (standing.get_height(), standing.get_height()))

    def test_every_player_picture_is_cut_with_the_same_box(self):
        standing, frames, box = sprites.playerPictures()
        for picture in [standing] + frames:
            self.assertTrue(box.contains(picture.get_bounding_rect()))

    def test_a_shared_box_keeps_a_figure_in_the_same_place(self):
        """Two frames of the same figure, one with a foot sticking out below: cut with one box, the figure lands on
        the same pixels in both."""
        figure = pygame.Surface((20, 20), pygame.SRCALPHA)
        figure.fill((200, 40, 60, 255), pygame.Rect(0, 0, 20, 10))
        withFoot = figure.copy()
        withFoot.fill((90, 60, 40, 255), pygame.Rect(8, 10, 4, 6))
        box = figure.get_bounding_rect().union(withFoot.get_bounding_rect())
        plain, stepping = sprites.shrinkToTile(figure, 10, box), sprites.shrinkToTile(withFoot, 10, box)
        for pixelY in range(10):
            for pixelX in range(10):
                if plain.get_at((pixelX, pixelY)).a:
                    self.assertEqual(plain.get_at((pixelX, pixelY)), stepping.get_at((pixelX, pixelY)))

    def test_the_player_casts_a_shadow_down_and_to_the_right(self):
        tile = pygame.Surface((10, 10), pygame.SRCALPHA)
        tile.set_at((0, 0), (255, 0, 0, 255))
        shadowed = sprites.withShadow(tile)
        self.assertEqual(tuple(shadowed.get_at((0, 0))), (255, 0, 0, 255))
        shadow = shadowed.get_at((1, 1))
        self.assertEqual((shadow.r, shadow.g, shadow.b), (0, 0, 0))
        self.assertGreater(shadow.a, 0)

    def test_a_big_picture_is_cut_into_one_piece_per_tile(self):
        giantPalette = sprites.enemyRoles(self.theme.colors, sprites.FIRE_GIANT_COLORS)
        quarters = sprites.makeGiantQuarters(sprites.FIRE_GIANT, giantPalette, 12)
        self.assertEqual(len(quarters), 4)
        for quarter in quarters:
            self.assertEqual(quarter.get_size(), (12, 12))

    def test_pits_and_holes_draw_at_tile_size(self):
        floorColor = self.theme.colors["floorStone"]
        for style in range(len(sprites.PIT_STYLES)):
            self.assertEqual(sprites.makePit(style, floorColor, 10).get_size(), (10, 10))
        self.assertEqual(sprites.makeHole("ns", 3, floorColor, 10).get_size(), (10, 10))

    def test_rope_pictures_and_floor_cracks_draw_at_tile_size(self):
        floorColor = self.theme.colors["floorStone"]
        self.assertEqual(sprites.makeRopedHole(floorColor, 10).get_size(), (10, 10))
        for stage in range(len(sprites.FLOOR_CRACKS)):
            self.assertEqual(sprites.makeFloorCrack(stage, floorColor, 10).get_size(), (10, 10))
        self.assertEqual(sprites.makeSurface(sprites.HANGING_ROPE, sprites.hangingRopeRoles(self.theme.colors), 10).get_size(), (10, 10))

    def test_there_are_three_crack_stages_each_ten_by_ten(self):
        self.assertEqual(len(sprites.FLOOR_CRACKS), 3)
        for rows in sprites.FLOOR_CRACKS + [sprites.ROPED_HOLE, sprites.HANGING_ROPE]:
            self.assertEqual([len(row) for row in rows], [10] * 10)

    def test_hole_shapes_are_repeatable_and_open_sides_have_no_lip(self):
        self.assertEqual(sprites.holeRows("e", 5), sprites.holeRows("e", 5))
        allOpen = sprites.holeRows("nesw", 1)
        self.assertNotIn("f", "".join(allOpen))  # no broken floor lip when every side is more hole
        closed = sprites.holeRows("", 1)
        self.assertNotIn("k", closed[0])  # with no hole above, the top edge is a lip of floor, never the black depth


class BuildSpritesTests(unittest.TestCase):
    """buildSprites makes every picture a floor needs, for any theme."""

    def test_every_theme_builds_a_full_sprite_set(self):
        for floorType in ("Mixed", "All Gold", "Mostly Wood", "Geode", "Iron Lode"):
            theme = themes.randomTheme(floorType)
            with self.subTest(theme=theme.name):
                pictures = sprites.buildSprites(theme.colors, 10)
                self.assertEqual(len(pictures["chests"]), len(sprites.CHEST_COLORS))
                self.assertEqual(set(pictures["player"]), set(sprites.PLAYER_TURNS))
                self.assertEqual(set(pictures["playerWalk"]), set(sprites.PLAYER_TURNS))
                self.assertEqual(set(pictures["enemies"]), set(sprites.ENEMY_SPRITES) | {sprites.CHIEFTAIN_NAME})
                self.assertEqual(len(pictures["unsealed"]), sprites.SHARD_FRAMES)
                self.assertEqual(set(pictures["plants"]), set(sprites.PLANT_SPRITES))
                self.assertEqual(set(pictures["stations"]), set(sprites.STATION_SPRITES))
                for facing in sprites.FACINGS:
                    self.assertEqual(pictures["enemies"]["Goblin"][facing].get_size(), (10, 10))

    def test_every_plant_kind_has_a_picture(self):
        self.assertEqual(set(sprites.PLANT_SPRITES), set(plants.PLANTS))


class GoblinArcherTests(unittest.TestCase):
    """The Goblin Archer and its arrow, from the design sheet."""

    def test_the_archer_is_drawn_like_any_other_enemy(self):
        pictures = sprites.buildSprites(themes.randomTheme("Mixed").colors, 10)
        for facing in sprites.FACINGS:
            self.assertEqual(pictures["enemies"]["Goblin Archer"][facing].get_size(), (10, 10))

    def test_its_bow_is_across_its_front(self):
        frontRows = sprites.GOBLIN_ARCHER[7:]
        self.assertTrue(any("w" in row for row in frontRows))
        self.assertTrue(any("x" in row for row in frontRows))

    def test_each_faction_dresses_it_in_its_own_leather(self):
        for look, colors in sprites.EXPANSION_LOOKS.items():
            with self.subTest(look=look):
                rows, palette = sprites.factionPictures(look)["Goblin Archer"]
                self.assertIs(rows, sprites.GOBLIN_ARCHER)
                self.assertEqual(palette["c"], colors["goblin"]["c"])
                self.assertEqual(palette["C"], colors["goblin"]["C"])


class GoblinChieftainTests(unittest.TestCase):
    """The Goblin Chieftain is a drawn picture (assets/goblinChieftain.png), shrunk and turned like the player."""

    def test_the_chieftain_has_a_tile_sized_picture_for_every_facing(self):
        for tileSize in (10, 12):
            pictures = sprites.makeChieftain(tileSize)
            with self.subTest(tileSize=tileSize):
                self.assertEqual(set(pictures), set(sprites.FACINGS))
                for picture in pictures.values():
                    self.assertEqual(picture.get_size(), (tileSize, tileSize))

    def test_every_floor_draws_the_chieftain_from_its_picture(self):
        pictures = sprites.buildSprites(themes.randomTheme("Mixed").colors, 10)
        expected = sprites.makeChieftain(10)
        for facing in sprites.FACINGS:
            drawn = pictures["enemies"][sprites.CHIEFTAIN_NAME][facing]
            self.assertEqual(pygame.image.tobytes(drawn, "RGBA"), pygame.image.tobytes(expected[facing], "RGBA"))

    def test_its_axe_points_the_way_it_faces(self):
        def middleOfBody(picture):
            """(column, row): the middle of its drawn pixels. Its wide body is behind the axe it holds forward."""
            spots = [(pixelX, pixelY) for pixelX in range(10) for pixelY in range(10) if picture.get_at((pixelX, pixelY)).a == 255]
            return sum(spot[0] for spot in spots) / len(spots), sum(spot[1] for spot in spots) / len(spots)
        pictures = sprites.makeChieftain(10)
        upColumn, upRow = middleOfBody(pictures[UP])
        downColumn, downRow = middleOfBody(pictures[DOWN])
        leftColumn, _ = middleOfBody(pictures[LEFT])
        rightColumn, _ = middleOfBody(pictures[RIGHT])
        self.assertGreater(upRow, downRow)
        self.assertGreater(leftColumn, rightColumn)

    def test_each_faction_dresses_it_in_its_own_cloth(self):
        for look, colors in sprites.EXPANSION_LOOKS.items():
            with self.subTest(look=look):
                picture = sprites.chieftainPicture(colors["chief"]["r"])
                drawn = {tuple(picture.get_at((pixelX, pixelY)))[:3] for pixelX in range(picture.get_width())
                         for pixelY in range(picture.get_height()) if picture.get_at((pixelX, pixelY)).a}
                self.assertIn(colors["chief"]["r"], drawn)
                self.assertNotIn(sprites.CHIEFTAIN_CLOTH, drawn)

    def test_a_wild_chieftain_keeps_its_red_tunic(self):
        picture = sprites.chieftainPicture()
        drawn = {tuple(picture.get_at((pixelX, pixelY)))[:3] for pixelX in range(picture.get_width())
                 for pixelY in range(picture.get_height()) if picture.get_at((pixelX, pixelY)).a}
        self.assertIn(sprites.CHIEFTAIN_CLOTH, drawn)

    def test_every_faction_has_its_own_chieftain(self):
        pictures = sprites.buildSprites(themes.randomTheme("Mixed").colors, 10)
        for look in sprites.EXPANSION_LOOKS:
            self.assertEqual(set(pictures["factions"][(sprites.CHIEFTAIN_NAME, look)]), set(sprites.FACINGS))


class ArrowTests(unittest.TestCase):
    """A Goblin Archer's arrow: turned to the nearest of 8 directions, fletched in its archer's faction cloth."""

    def headAndTail(self, rows):
        """(where its arrowhead is, where its fletching is): the middle of each, as (column, row)."""
        def middle(letter):
            spots = [(column, row) for row, line in enumerate(rows) for column, found in enumerate(line) if found == letter]
            return (sum(column for column, _ in spots) / len(spots), sum(row for _, row in spots) / len(spots))
        return middle("S"), middle("f")

    def test_the_eight_directions_go_clockwise_from_right(self):
        neighbors = {(1, 0): 0, (1, 1): 1, (0, 1): 2, (-1, 1): 3, (-1, 0): 4, (-1, -1): 5, (0, -1): 6, (1, -1): 7}
        for (columnStep, rowStep), direction in neighbors.items():
            with self.subTest(step=(columnStep, rowStep)):
                self.assertEqual(sprites.arrowDirection(5, 5, 5 + columnStep * 4, 5 + rowStep * 4), direction)

    def test_an_odd_angle_takes_the_nearest_direction(self):
        self.assertEqual(sprites.arrowDirection(0, 0, 5, 1), 0, "mostly right")
        self.assertEqual(sprites.arrowDirection(0, 0, 4, 3), 1, "closer to down-right than to right")

    def test_every_direction_points_the_way_it_flies(self):
        steps = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
        for direction, (columnStep, rowStep) in enumerate(steps):
            with self.subTest(direction=direction):
                (headColumn, headRow), (tailColumn, tailRow) = self.headAndTail(sprites.arrowRows("flight", direction))
                self.assertGreater((headColumn - tailColumn) * columnStep + (headRow - tailRow) * rowStep, 0)

    def test_right_and_down_right_are_drawn_and_the_rest_are_turned(self):
        self.assertEqual(sprites.arrowRows("flight", 0), sprites.ARROW_FLIGHT["straight"])
        self.assertEqual(sprites.arrowRows("flight", 1), sprites.ARROW_FLIGHT["diagonal"])
        self.assertEqual(sprites.arrowRows("miss2", 4), sprites.rotateClockwise(sprites.ARROW_MISS["straight"][1], 2))
        self.assertEqual(sprites.arrowRows("hit1", 7), sprites.rotateClockwise(sprites.ARROW_HIT["diagonal"][0], 3))

    def test_a_wild_archers_fletching_is_red(self):
        self.assertEqual(sprites.arrowColors(None), sprites.ARROW_COLORS)

    def test_a_faction_archers_fletching_is_its_cloth(self):
        for look, colors in sprites.EXPANSION_LOOKS.items():
            with self.subTest(look=look):
                arrowColors = sprites.arrowColors(look)
                self.assertEqual(arrowColors["f"], colors["goblin"]["c"])
                self.assertEqual((arrowColors["a"], arrowColors["S"]), (sprites.ARROW_COLORS["a"], sprites.ARROW_COLORS["S"]))

    def test_every_look_frame_and_direction_is_built(self):
        arrows = sprites.buildSprites(themes.randomTheme("Mixed").colors, 20)["arrows"]
        self.assertEqual(set(arrows), {None, *sprites.EXPANSION_LOOKS})
        for look, frames in arrows.items():
            with self.subTest(look=look):
                self.assertEqual(set(frames), set(sprites.ARROW_FRAMES))
                for pictures in frames.values():
                    self.assertEqual(len(pictures), 8)
                    self.assertEqual(pictures[0].get_size(), (20, 20))


class PickerTests(unittest.TestCase):
    """The helpers that pick a chest color, pit style or Unsealed frame."""

    def test_a_chest_keeps_its_color_and_colors_vary(self):
        picks = [sprites.chestColorFor(position) for position in range(200)]
        self.assertEqual(picks, [sprites.chestColorFor(position) for position in range(200)])
        self.assertTrue(all(0 <= pick < len(sprites.CHEST_COLORS) for pick in picks))
        self.assertEqual(len(set(picks)), len(sprites.CHEST_COLORS))

    def test_a_door_keeps_its_pit_style(self):
        for position in (0, 17, 4021):
            style = sprites.pitStyleFor(position)
            self.assertEqual(style, sprites.pitStyleFor(position))
            self.assertIn(style, range(len(sprites.PIT_STYLES)))

    def test_the_unsealed_shards_go_all_the_way_round(self):
        self.assertEqual(sprites.shardFrameFor(0), 0)
        self.assertEqual(sprites.shardFrameFor(sprites.SHARD_TURN_SECONDS / 2), sprites.SHARD_FRAMES // 2)
        self.assertEqual(sprites.shardFrameFor(sprites.SHARD_TURN_SECONDS), 0)

    def test_unsealed_frames_differ_as_the_shards_turn(self):
        colors = themes.randomTheme("Mixed").colors
        firstFrame = sprites.unsealedFrame(colors, 0)
        self.assertEqual(len(firstFrame), 10)
        self.assertNotEqual(firstFrame, sprites.unsealedFrame(colors, sprites.SHARD_FRAMES // 8))


if __name__ == "__main__":
    pygame.init()
    unittest.main()


class PitchBoltTests(unittest.TestCase):
    """The Sealed Pattern's Pitch Bolt: a bullet-sized drop whose glint turns round it, then a three-frame hit."""

    def test_in_flight_it_is_bullet_sized(self):
        for rows in sprites.PITCH_BOLT_FLIGHT:
            filled = [(x, y) for y, row in enumerate(rows) for x, letter in enumerate(row) if letter != "."]
            width = max(x for x, _ in filled) - min(x for x, _ in filled) + 1
            height = max(y for _, y in filled) - min(y for _, y in filled) + 1
            self.assertLessEqual((width, height), (4, 4))

    def test_the_glint_turns_round_it(self):
        glints = [next((x, y) for y, row in enumerate(rows) for x, letter in enumerate(row) if letter == "s")
                  for rows in sprites.PITCH_BOLT_FLIGHT]
        self.assertEqual(len(set(glints)), 4, "a different corner each frame")

    def test_no_seal_gold(self):
        self.assertEqual(set(sprites.PITCH_BOLT_COLORS), {"p", "P", "s"})

    def test_the_frames_follow_the_clock(self):
        frameSeconds = sprites.PITCH_BOLT_FRAME_MS / 1000
        self.assertEqual([sprites.pitchBoltFrame(step * frameSeconds + 0.001) for step in range(5)], [0, 1, 2, 3, 0])
        self.assertEqual([sprites.pitchHitFrame(age) for age in (-0.5, 0, 0.4, 0.7, 1.0)], [0, 0, 1, 2, 2])

    def test_they_are_built_for_every_theme(self):
        pygame.init()
        built = sprites.buildSprites(themes.randomTheme("Mixed").colors, 20)
        self.assertEqual(len(built["pitchBolt"]), 4)
        self.assertEqual(len(built["pitchHit"]), 3)


class BodyTests(unittest.TestCase):
    """Dead bodies (bodies.py): the hand-drawn ones from the design sheet, the ones made from a unit's own picture,
    and how they look as they decay."""

    def test_the_drawn_units_have_every_pose(self):
        self.assertEqual(set(sprites.BODY_SPRITES), {"Goblin", "Goblin Chieftain", "Dire Rat", "Dire Mole", "Unsealed"})
        for unit, poses in sprites.BODY_SPRITES.items():
            self.assertEqual(set(poses), {"down", "side", "up", "bones"}, unit)

    def test_no_body_has_eyes(self):
        for unit, colors in sprites.BODY_COLORS.items():
            self.assertNotIn("e", colors, unit)

    def test_the_poses_differ(self):
        for unit, poses in sprites.BODY_SPRITES.items():
            self.assertEqual(len({tuple(poses[pose]) for pose in ("down", "side", "up")}), 3, unit)

    def test_enemy_names_find_their_bodies(self):
        self.assertIs(sprites.bodyPictures("Goblin Chieftan")[0], sprites.BODY_SPRITES["Goblin Chieftain"])
        self.assertIs(sprites.bodyPictures("Goblin Farmer")[0], sprites.BODY_SPRITES["Goblin"])

    def test_other_units_get_a_body_made_from_their_picture(self):
        rows, colors = sprites.ENEMY_SPRITES["Dweller Guard"]
        poses, bodyColors = sprites.bodyPictures("Dweller Guard")
        self.assertEqual(poses["down"], sprites.rotateClockwise(rows, 1))
        self.assertEqual(poses["up"], sprites.rotateClockwise(rows, 2))
        self.assertTrue(set("".join(poses["bones"])) <= {".", "o"})
        self.assertIn("o", "".join(poses["bones"]))
        self.assertLessEqual(set(colors), set(bodyColors))

    def test_a_giant_is_shrunk_to_one_tile(self):
        poses, _ = sprites.bodyPictures("Fire Giant")
        self.assertEqual((len(poses["down"]), len(poses["down"][0])), (10, 10))

    def test_anything_unknown_leaves_a_goblins_body(self):
        self.assertIs(sprites.bodyPictures("Nobody")[0], sprites.BODY_SPRITES["Goblin"])

    def test_fresh_it_looks_as_drawn(self):
        rows, palette, solid = sprites.bodyLook("Goblin", "side", 0, 0)
        self.assertEqual(rows, sprites.BODY_SPRITES["Goblin"]["side"])
        self.assertEqual(palette["c"], sprites.BODY_COLORS["Goblin"]["c"])
        self.assertEqual(solid, 1)

    def test_it_rots_then_turns_to_bones_then_fades(self):
        from cruel.world import bodies
        fresh = sprites.BODY_COLORS["Goblin"]["c"]
        rotted = sprites.bodyLook("Goblin", "down", bodies.ROT_FULL_TURNS, 0)[1]["c"]
        self.assertNotEqual(rotted, fresh)
        self.assertEqual(sprites.bodyLook("Goblin", "down", bodies.ROT_FULL_TURNS, 0)[1]["o"], sprites.BONE_COLORS["o"], "bones don't rot")
        halfway = sprites.bodyLook("Goblin", "down", (bodies.ROT_FULL_TURNS + bodies.SKELETAL_TURNS) // 2, 0)[0]
        down, bones = sprites.BODY_SPRITES["Goblin"]["down"], sprites.BODY_SPRITES["Goblin"]["bones"]
        fromBones = sum(1 for y in range(10) for x in range(10) if down[y][x] != bones[y][x] and halfway[y][x] == bones[y][x])
        differing = sum(1 for y in range(10) for x in range(10) if down[y][x] != bones[y][x])
        self.assertTrue(0.3 * differing < fromBones < 0.7 * differing, (fromBones, differing))
        self.assertEqual(sprites.bodyLook("Goblin", "down", bodies.SKELETAL_TURNS, 0)[0], bones)
        self.assertEqual(sprites.bodyLook("Goblin", "down", bodies.CRUMBLE_TURNS, 0)[2], 1)
        self.assertAlmostEqual(sprites.bodyLook("Goblin", "down", (bodies.CRUMBLE_TURNS + bodies.DECAY_TURNS) // 2, 0)[2], 0.5)

    def test_variants_lose_different_pixels_first(self):
        from cruel.world import bodies
        age = (bodies.ROT_FULL_TURNS + bodies.SKELETAL_TURNS) // 2
        looks = {tuple(sprites.bodyLook("Goblin", "down", age, variant)[0]) for variant in range(bodies.VARIANTS)}
        self.assertEqual(len(looks), bodies.VARIANTS)

    def test_it_is_drawn_turned_and_mirrored(self):
        pygame.init()
        colors = themes.randomTheme("Mixed").colors
        plain = sprites.makeBody(colors, "Goblin", "down", 0, 0, 0, False, 10)
        turned = sprites.makeBody(colors, "Goblin", "down", 0, 0, 1, False, 10)
        mirrored = sprites.makeBody(colors, "Goblin", "down", 0, 0, 0, True, 10)
        def pixels(surface):
            return [tuple(surface.get_at((x, y))) for y in range(10) for x in range(10)]
        self.assertNotEqual(pixels(plain), pixels(turned))
        self.assertNotEqual(pixels(plain), pixels(mirrored))
        from cruel.world import bodies
        crumbling = sprites.makeBody(colors, "Goblin", "bones", (bodies.CRUMBLE_TURNS + bodies.DECAY_TURNS) // 2, 0, 0, False, 10)
        self.assertEqual(crumbling.get_alpha(), 127)
