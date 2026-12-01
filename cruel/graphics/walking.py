"""The player's walk: stepping onto a next-door tile, the Torchbearer is drawn moving smoothly from the tile it left
to the one it stepped onto, and arrives just as the step's action is done (when you can act again).

On the map you're on the new tile from the start of the step (that's where enemies find you). Only the picture,
and the camera with it, catch up over the step.

The walk sheet has four frames (sprites.PLAYER_WALK_PICTURE): 1 step, 2 pass, 3 step on the other foot, 4 pass.
Each step shows its step frame for the first half and the pass frame for the second, and the feet take turns:
odd steps play frames 1 and 2, even steps 3 and 4. Holding a direction chains the steps into a 1-2-3-4 loop, and
a faster Torchbearer strides faster with no extra timing to tune."""


class Walk:
    """One step: from fromPosition to the next-door toPosition (map positions), starting at startedAt and taking
    length (both in gameManager.gameTime milliseconds). stepNumber counts your steps, so the feet take turns."""

    def __init__(self, fromPosition, toPosition, startedAt, length, stepNumber, rowLength):
        self.fromPosition = fromPosition
        self.toPosition = toPosition
        self.startedAt = startedAt
        self.length = length
        self.stepNumber = stepNumber
        self.columnsMoved = toPosition % rowLength - fromPosition % rowLength
        self.rowsMoved = toPosition // rowLength - fromPosition // rowLength

    def progress(self, now):
        """How far along the step is: 0 just left, 1 arrived."""
        if self.length <= 0:
            return 1.0
        return min(1.0, max(0.0, (now - self.startedAt) / self.length))

    def isOver(self, now):
        return self.progress(now) >= 1

    def frame(self, now):
        """Which walk frame shows (0-3), or None once the step is over and you're standing."""
        if self.isOver(now):
            return None
        firstFrame = 0 if self.stepNumber % 2 == 1 else 2
        pastHalfway = self.progress(now) >= 0.5
        return firstFrame + (1 if pastHalfway else 0)

    def drawnOffset(self, now):
        """(columns, rows) from toPosition to where the picture is drawn: the whole step back at the start, nothing
        on arrival."""
        stillToGo = 1 - self.progress(now)
        return -self.columnsMoved * stillToGo, -self.rowsMoved * stillToGo
