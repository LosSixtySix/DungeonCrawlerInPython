"""Real time: the world runs on a clock instead of waiting for you to move.

gameManager.gameTime counts the milliseconds of the run. It runs while you play, including while windows are open
(inventory, crafting, a shop...). It stops only for the pause menu and the developer console.

Every unit has its own clock. A unit acts once every ACTION_MS / its speed (a speed 1 unit every 250 ms, a Dire Rat
at speed 1.25 every 200 ms), whenever its time comes up (unit.readyAt). Units are checked every STEP_MS.

You're on a clock too. Moving, attacking, equipping and the rest spend your actions, and you can't act again until
they're done (gameManager.playerReadyAt). A key pressed before then is held (gameManager.queuedKey) and happens as
soon as you're ready, so a quick press is never lost.

Everything else (fire, blood, smoke, plants, bodies, buffs, floor events, the floors near you...) takes a turn every
ACTION_MS (gameManager.worldTick). So anything that lasts N turns now lasts N * ACTION_MS."""

ACTION_MS = 250     # how long one action takes at speed 1 (and how long a world turn is)
STEP_MS = 50        # how often units are checked for whether their time to act has come
MAX_FRAME_MS = 100  # the most time one frame can pass: a stalled frame (dragging the window...) doesn't skip ahead


def start(game):
    """A new run's clock, at zero."""
    game.gameTime = 0
    game.nextStep = STEP_MS
    game.nextWorldTick = ACTION_MS
    game.playerReadyAt = 0


def cooldown(speed):
    """How long one action takes at this speed (ms)."""
    return ACTION_MS / speed


def isRunning(game):
    """Time passes while you're playing, except in the pause menu and the developer console."""
    return game.scene == "playing" and game.pausePage is None and not game.console.open


def playerReady(game):
    """Your last action is done, so you can act again."""
    return game.gameTime >= game.playerReadyAt


def advance(game, milliseconds):
    """milliseconds of the run pass: units act as their times come up, and the world takes its turns."""
    end = game.gameTime + milliseconds
    while min(game.nextStep, game.nextWorldTick) <= end:
        game.gameTime = min(game.nextStep, game.nextWorldTick)
        if game.gameTime == game.nextStep:
            game.nextStep += STEP_MS
        if game.gameTime == game.nextWorldTick:
            game.nextWorldTick += ACTION_MS
            game.worldTick()  # (units act as part of it)
        else:
            game.MoveEnemies()
    game.gameTime = end
    game.change = True


def actionsDue(game, unit):
    """How many actions a unit takes now: one for each time its clock has come up since it last acted. A new unit,
    or one back from a floor nobody was near, starts fresh and acts right away. One with no speed never acts."""
    if unit.speed <= 0:
        return 0
    wait = cooldown(unit.speed)
    readyAt = getattr(unit, "readyAt", None)
    if readyAt is None or readyAt < game.gameTime - wait:
        readyAt = game.gameTime
    actions = 0
    while readyAt <= game.gameTime:
        actions += 1
        readyAt += wait
    unit.readyAt = readyAt
    return actions
