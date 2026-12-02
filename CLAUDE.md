# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Run the game
uv run python -m baseball
# Or on Windows: double-click run.bat

# Run all tests
uv run python -m pytest tests/

# Run a single test
uv run python -m pytest tests/test_rules.py::OutcomeTest::test_strikeout_keeps_runners

# Run balance simulation (N defaults to 1000 games)
uv run python -m baseball.simulate 500
```

The project uses `uv` for dependency management — do not use pip directly.

## Architecture

The codebase separates concerns strictly into three layers:

**Pure logic (no pygame):** `rules.py` contains all baseball rules — pitch selection, swing classification, base advancement, scoring — with no pygame imports. This allows testing without a display. `config.py` holds all balance constants (pitch speeds, timing windows, hit probabilities, visual shake/hitstop values) and is the only file to edit for balance tuning.

**Game state machine:** `game.py` owns the `Game` class which runs the state machine `idle → ready → windup → flight → result → (loop) → over`. It calls into `rules.py` for all decisions and fires an `on_outcome` callback for side effects (sound, haptics). The game clock advances in `update(dt_ms)` and is capped at 50ms per tick to prevent ball teleportation when the window is moved.

**Presentation layer:** `render.py` reads game state but never mutates it. All coordinates are in a 540×900 logical-pixel space and scaled by a `Painter` wrapper. `ui.py` draws the title screen and game-over panel in the same coordinate space. `sound.py` synthesizes all audio procedurally (no audio files required). `main.py` wires everything together: it polls input at ~1ms intervals and renders at 60 fps, keeping swing timing precision independent of frame rate.

**Persistence:** `storage.py` saves player profile and daily rankings to `data/save.json`. Rankings are keyed by ISO date — they reset automatically at midnight with no extra logic.

**Player photos:** Place `assets/batter.png` (or `.jpg`) and `assets/pitcher.png` to replace the vector-drawn faces. `render.py` falls back to procedural art when photos are absent.

## Testing notes

`tests/test_app.py` sets `SDL_VIDEODRIVER=dummy` and `SDL_AUDIODRIVER=dummy` before importing pygame, so the full `App` can be exercised headlessly including draw calls. `tests/test_rules.py` tests pure logic and needs no special setup.

The `fixed(values)` helper in `test_rules.py` creates a deterministic RNG from a list, which is the standard pattern for unit-testing pitch/swing outcomes.
