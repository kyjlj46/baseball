"""창 없이(SDL dummy) 실제 App 의 입력, 화면 전환, 저장 흐름을 검증한다."""
import os
import tempfile
import unittest
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from baseball import render, ui
from baseball.main import App
from baseball.storage import Store


def key(code):
    return pygame.event.Event(pygame.KEYDOWN, key=code, mod=0, unicode="", scancode=0)


def click(app, logical):
    pos = (app.stage.x + logical[0] * app.scale, app.stage.y + logical[1] * app.scale)
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1)


class AppFlowTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(pygame.quit)
        self.path = Path(temp.name) / "save.json"
        self.app = App(Store(self.path))

    def send(self, *events):
        for event in events:
            pygame.event.post(event)
        self.app.process(16)
        self.app.draw()

    def play_until_over(self):
        app = self.app
        for _ in range(100000):
            if app.screen_name == "over":
                return
            self.send()
        self.fail("경기가 끝나지 않음")

    def test_full_flow(self):
        app = self.app
        self.send(pygame.event.Event(pygame.TEXTEDITING, text="테", start=0, length=1))
        self.assertEqual(app.composing, "테")
        self.send(key(pygame.K_RETURN))
        self.assertEqual(app.screen_name, "title", "조합 중 Enter 는 시작하지 않는다")

        self.send(pygame.event.Event(pygame.TEXTINPUT, text="테스터의아주아주긴닉네임입니다"))
        self.assertEqual(len(app.name), 10)
        self.send(key(pygame.K_BACKSPACE))
        self.assertEqual(len(app.name), 9)
        self.send(click(app, ui.LEFT_BOX.center))
        self.assertEqual(app.side, "left")
        self.send(click(app, ui.START_BOX.center))
        self.assertEqual(app.screen_name, "play")
        self.assertEqual(app.game.side, "left")

        self.send(key(pygame.K_SPACE))
        self.assertGreaterEqual(app.game.swing_at, 0, "대기 중 스윙은 모션만 나온다")
        self.assertEqual(app.game.pitches_thrown, 0)

        self.play_until_over()
        self.assertEqual(app.game.line.outs, 3)
        self.assertEqual(len(app.ranked), 1)

        self.send(key(pygame.K_SPACE))
        self.assertEqual(app.screen_name, "over", "스페이스바로는 재시작하지 않는다")
        self.send(click(app, ui.retry_box(len(app.ranked)).center))
        self.assertEqual(app.screen_name, "play")
        self.assertEqual(app.game.line.outs, 0)

        self.assertEqual(Store(self.path).load_profile(), (app.name, "left"))

    def test_empty_name_gets_default(self):
        self.send(key(pygame.K_RETURN))
        self.assertEqual(self.app.player, "선수")

    def test_focus_loss_pauses(self):
        app = self.app
        self.send(key(pygame.K_RETURN))
        self.send(pygame.event.Event(pygame.WINDOWFOCUSLOST))
        before = app.game.clock
        self.send()
        self.assertEqual(app.game.clock, before)
        self.send(pygame.event.Event(pygame.WINDOWFOCUSGAINED))
        self.send()
        self.assertGreater(app.game.clock, before)

    def test_click_mapping_survives_resize(self):
        app = self.app
        pygame.display.set_mode((1000, 500), pygame.RESIZABLE)
        app.layout()
        self.assertEqual(app.stage.height, 500)
        self.assertEqual(app.field.get_size(), app.stage.size)
        self.send(click(app, ui.LEFT_BOX.center))
        self.assertEqual(app.side, "left")
        outside = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(5, 5), button=1)
        self.send(key(pygame.K_RETURN))
        self.send(outside)
        self.assertEqual(app.game.swing_at, float("-inf"), "무대 밖 클릭은 스윙이 아니다")

    def test_ball_lands_exactly_on_mark(self):
        app = self.app
        self.send(key(pygame.K_RETURN))
        game = app.game
        while game.pitch is None:
            game.update(16)
        x, y, _ = render.ball_at(game.pitch, 1)
        self.assertAlmostEqual(x, render.ZONE_X + game.pitch.nx * render.ZONE_HW)
        self.assertAlmostEqual(y, render.ZONE_Y + game.pitch.ny * render.ZONE_HH)


if __name__ == "__main__":
    unittest.main()
