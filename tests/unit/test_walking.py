"""The player's walk (walking.py): one step from a tile to the next door one, drawn moving over the step's time,
with the walk sheet's frames timed to it.

Unit tests; the game manager's side is in tests/integration/test_walking.py."""
import unittest

from cruel.graphics import walking

ROW_LENGTH = 20
STEP_MS = 250


def stepRight(stepNumber=1, startedAt=1000):
    """A step from column 5 to column 6 on row 3."""
    start = 3 * ROW_LENGTH + 5
    return walking.Walk(start, start + 1, startedAt, STEP_MS, stepNumber, ROW_LENGTH)


class ProgressTests(unittest.TestCase):
    def test_a_step_runs_from_its_start_to_the_end_of_its_length(self):
        walk = stepRight()
        self.assertEqual(walk.progress(1000), 0)
        self.assertEqual(walk.progress(1125), 0.5)
        self.assertEqual(walk.progress(1250), 1)

    def test_progress_stays_between_nothing_and_arrived(self):
        walk = stepRight()
        self.assertEqual(walk.progress(900), 0)
        self.assertEqual(walk.progress(5000), 1)

    def test_a_step_is_over_once_its_time_is_up(self):
        walk = stepRight()
        self.assertFalse(walk.isOver(1249))
        self.assertTrue(walk.isOver(1250))

    def test_a_step_with_no_time_is_already_over(self):
        walk = walking.Walk(0, 1, 1000, 0, 1, ROW_LENGTH)
        self.assertTrue(walk.isOver(1000))


class FrameTests(unittest.TestCase):
    def test_an_odd_step_shows_the_first_step_frame_then_the_first_pass_frame(self):
        walk = stepRight(stepNumber=1)
        self.assertEqual(walk.frame(1000), 0)
        self.assertEqual(walk.frame(1124), 0)
        self.assertEqual(walk.frame(1125), 1)
        self.assertEqual(walk.frame(1249), 1)

    def test_an_even_step_steps_on_the_other_foot(self):
        walk = stepRight(stepNumber=2)
        self.assertEqual(walk.frame(1000), 2)
        self.assertEqual(walk.frame(1200), 3)

    def test_no_frame_once_you_have_arrived(self):
        self.assertIsNone(stepRight().frame(1250))


class DrawnOffsetTests(unittest.TestCase):
    def test_you_are_drawn_a_whole_tile_back_as_the_step_starts(self):
        self.assertEqual(stepRight().drawnOffset(1000), (-1, 0))

    def test_you_are_drawn_halfway_at_the_middle_of_the_step(self):
        self.assertEqual(stepRight().drawnOffset(1125), (-0.5, 0))

    def test_you_are_drawn_on_your_tile_once_you_arrive(self):
        columns, rows = stepRight().drawnOffset(1250)
        self.assertEqual((abs(columns), abs(rows)), (0, 0))

    def test_stepping_up_draws_you_below_your_new_tile(self):
        start = 3 * ROW_LENGTH + 5
        walk = walking.Walk(start, start - ROW_LENGTH, 0, STEP_MS, 1, ROW_LENGTH)
        self.assertEqual(walk.drawnOffset(0), (0, 1))


if __name__ == "__main__":
    unittest.main()
