import json
import random
import tempfile
import unittest
from datetime import date
from pathlib import Path

from baseball import config as cfg
from baseball import rules as R
from baseball.game import Game
from baseball.rules import Entry, Line
from baseball.storage import Store

EMPTY = (False, False, False)


def never():
    return 0.999


def fixed(values):
    state = {"i": 0}

    def rng():
        value = values[state["i"] % len(values)]
        state["i"] += 1
        return value
    return rng


def run_until(game, cond, limit=200000):
    for _ in range(limit):
        if cond():
            return
        game.update(4)
    raise AssertionError("조건에 도달하지 못함")


class OutcomeTest(unittest.TestCase):
    def test_strikeout_keeps_runners(self):
        line, text, new_batter = R.apply_outcome(Line(strikes=2, bases=(True, False, True)), "whiff")
        self.assertEqual(line.bases, (True, False, True))
        self.assertEqual((line.outs, line.balls, line.strikes), (1, 0, 0))
        self.assertEqual((text, new_batter), ("삼진!", True))

    def test_foul(self):
        self.assertEqual(R.apply_outcome(Line(strikes=2), "foul")[0].strikes, 2)
        self.assertEqual(R.apply_outcome(Line(strikes=1), "foul")[0].strikes, 2)

    def test_hits_advance_runners(self):
        line = R.apply_outcome(Line(bases=(True, False, True)), "single")[0]
        self.assertEqual((line.bases, line.score), ((True, True, False), 1))
        line = R.apply_outcome(Line(bases=(True, True, False)), "double")[0]
        self.assertEqual((line.bases, line.score), ((False, True, True), 1))
        line = R.apply_outcome(Line(bases=(True, True, True)), "homer")[0]
        self.assertEqual((line.bases, line.score, line.homers), (EMPTY, 4, 1))

    def test_walk_forces_only(self):
        line = R.apply_outcome(Line(balls=3, bases=(False, True, False)), "ball")[0]
        self.assertEqual(line.bases, (True, True, False))
        line = R.apply_outcome(Line(balls=3, bases=(True, False, True)), "ball")[0]
        self.assertEqual((line.bases, line.score), ((True, True, True), 0))
        line, text, _ = R.apply_outcome(Line(balls=3, bases=(True, True, True)), "ball")
        self.assertEqual((line.bases, line.score, text), ((True, True, True), 1, "밀어내기!"))

    def test_unknown_kind_rejected(self):
        with self.assertRaises(ValueError):
            R.apply_outcome(Line(), "triple")


class PitchTest(unittest.TestCase):
    def test_level_boundaries(self):
        self.assertEqual([R.level_for(s) for s in (0, 4, 5, 9, 10, 14, 15, 99)], [1, 1, 2, 2, 3, 3, 4, 4])

    def test_pitch_table(self):
        self.assertEqual(len(cfg.PITCHES), 13)
        light = next(p for p in cfg.PITCHES if p.id == "light")
        self.assertEqual((light.kmh, light.strike), (400, 0.9))
        magic = [p for p in cfg.PITCHES if p.ghost or p.profile == "accel" or p.kmh == 400]
        self.assertTrue(all(p.weights[0] == 0 for p in magic))

    def test_all_pitches_reachable_at_top_level(self):
        seen = {R.pick_pitch(4, random.random).id for _ in range(3000)}
        self.assertEqual(len(seen), 13)

    def test_classify_swing(self):
        self.assertEqual(R.classify_swing(0, True, 1, never), "homer")
        self.assertEqual(R.classify_swing(20, True, 1, never), "double")
        self.assertEqual(R.classify_swing(-40, True, 1, never), "single")
        self.assertEqual(R.classify_swing(70, True, 1, never), "foul")
        self.assertEqual(R.classify_swing(200, True, 1, never), "whiff")
        self.assertEqual(R.classify_swing(0, False, 1, never), "single")
        self.assertEqual(R.classify_swing(40, True, 1, lambda: 0), "out")

    def test_locations_match_call(self):
        for _ in range(500):
            nx, ny = R.pick_location(True, random.random)
            self.assertTrue(abs(nx) <= 1 and abs(ny) <= 1)
            nx, ny = R.pick_location(False, random.random)
            self.assertTrue(abs(nx) > 1 or abs(ny) > 1)


class RankingTest(unittest.TestCase):
    def test_ties_share_rank(self):
        ranked = R.rank_entries([
            Entry("a", 3, 1), Entry("b", 3, 2), Entry("c", 3, 1), Entry("d", 1, 0),
        ])
        self.assertEqual([(e.name, rank) for rank, e in ranked], [("b", 1), ("a", 2), ("c", 2), ("d", 4)])

    def test_merge_keeps_best(self):
        board = R.merge_best([], Entry("a", 3, 0))
        board = R.merge_best(board, Entry("a", 1, 5))
        self.assertEqual(board, [Entry("a", 3, 0)])
        board = R.merge_best(board, Entry("a", 3, 2))
        self.assertEqual(board, [Entry("a", 3, 2)])


class GameTest(unittest.TestCase):
    def test_take_is_called_and_mark_stays(self):
        game = Game(rng=fixed([0, 0, 0.5, 0.5, 0.5, 0.5]))
        game.start()
        run_until(game, lambda: game.phase == "result")
        self.assertEqual((game.outcome.kind, game.line.strikes, len(game.marks)), ("called", 1, 1))
        run_until(game, lambda: game.phase == "ready")
        self.assertEqual(len(game.marks), 1)

    def test_perfect_timing_is_homer_and_clears_marks(self):
        game = Game(rng=fixed([0, 0, 0.5, 0.5, 0.5, 0.5, 0.999]))
        game.start()
        run_until(game, lambda: game.phase == "windup")
        run_until(game, lambda: game.clock >= game.pitch.arrive_at - cfg.SWING_CONTACT_MS)
        game.swing()
        run_until(game, lambda: game.phase == "result")
        self.assertEqual((game.outcome.kind, game.line.score, game.line.homers), ("homer", 1, 1))
        run_until(game, lambda: game.phase == "ready")
        self.assertEqual(game.marks, [])

    def test_windup_swing_whiffs_after_arrival(self):
        game = Game(rng=fixed([0, 0, 0.5, 0.5, 0.5, 0.5]))
        game.start()
        run_until(game, lambda: game.phase == "windup")
        game.swing()
        self.assertEqual(game.pitch.swing_kind, "whiff")
        run_until(game, lambda: game.phase == "result")
        self.assertGreaterEqual(game.clock, game.pitch.arrive_at)
        self.assertEqual(game.line.strikes, 1)

    def test_second_swing_ignored(self):
        game = Game(rng=fixed([0, 0, 0.5, 0.5, 0.5, 0.5, 0.999]))
        game.start()
        run_until(game, lambda: game.phase == "windup")
        game.swing()
        first = game.swing_at
        game.update(4)
        game.swing()
        self.assertEqual(game.swing_at, first)

    def test_game_ends_without_swinging(self):
        game = Game()
        game.start()
        run_until(game, lambda: game.phase == "over")
        self.assertEqual(game.line.outs, 3)


class StoreTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "sub" / "save.json"
        self.store = Store(self.path)

    def test_ranking_resets_on_new_day(self):
        self.store.record(Entry("a", 5, 1), date(2026, 11, 3))
        self.assertEqual(len(self.store.record(Entry("b", 1, 0), date(2026, 11, 3))), 2)
        self.assertEqual(self.store.record(Entry("c", 1, 0), date(2026, 11, 4)), [Entry("c", 1, 0)])

    def test_profile_survives_ranking_write(self):
        self.store.save_profile("타자", "left")
        self.store.record(Entry("타자", 1, 0))
        self.assertEqual(Store(self.path).load_profile(), ("타자", "left"))

    def test_corrupt_file_is_ignored(self):
        self.path.parent.mkdir(parents=True)
        for bad in ("{not json", "[1, 2]", json.dumps({"profile": 3, "rank_date": "2026-11-03", "entries": [{"x": 1}]})):
            self.path.write_text(bad, encoding="utf-8")
            self.assertEqual(self.store.load_profile(), ("", "right"))
            entries = self.store.record(Entry("a", 1, 0), date(2026, 11, 3))
            self.assertEqual(entries, [Entry("a", 1, 0)])


if __name__ == "__main__":
    unittest.main()
