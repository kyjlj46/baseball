"""화면 연결: 입력, 패널, 저장, 프레임 루프"""
import time

import pygame

from baseball import config as cfg
from baseball import render, ui
from baseball.game import Game
from baseball.rules import Entry, rank_entries
from baseball.sound import Sounds
from baseball.storage import Store

FRAME_S = 1 / 60
NAME_LIMIT = 10
LETTERBOX = (11, 20, 16)


class App:
    def __init__(self, store=None):
        self.store = store or Store()
        pygame.mixer.pre_init(22050, -16, 1, 256)
        pygame.init()
        pygame.display.set_caption("풀스윙 야구")

        desktop_h = pygame.display.get_desktop_sizes()[0][1]
        height = min(render.H, max(480, desktop_h - 100))
        pygame.display.set_mode((height * render.W // render.H, height), pygame.RESIZABLE)

        self.fonts = render.Fonts()
        self.pads = {}
        self.running = True
        self.paused = False
        self.hitstop = 0.0
        self.sounds = Sounds()

        self.name, self.side = self.store.load_profile()
        self.composing = ""
        self.game = Game(side=self.side)
        self.screen_name = "title"
        self.ranked = []
        self.player = ""

        self.field = None
        self.field_key = None
        self.stage = None
        self.layout()
        self.enter_title_input()

    def layout(self):
        """창 크기에 맞춰 무대를 가운데 배치한다. 비율이 달라도 게임 좌표는 그대로다."""
        win_w, win_h = pygame.display.get_surface().get_size()
        scale = min(win_w / render.W, win_h / render.H)
        width = max(1, round(render.W * scale))
        height = max(1, round(render.H * scale))
        self.stage = pygame.Rect((win_w - width) // 2, (win_h - height) // 2, width, height)
        self.scale = scale
        if self.field_key != (width, height):
            self.field = render.build_field((width, height), self.fonts, scale)
            self.field_key = (width, height)

    def enter_title_input(self):
        pygame.key.set_repeat(400, 40)  # 닉네임을 지울 때 Backspace 를 누르고 있을 수 있게 한다.
        pygame.key.start_text_input()

    def to_logical(self, pos):
        return (
            (pos[0] - self.stage.x) / self.scale,
            (pos[1] - self.stage.y) / self.scale,
        )

    def start_game(self):
        self.player = self.name.strip() or "선수"
        self.store.save_profile(self.player, self.side)
        self.game = Game(side=self.side, on_outcome=self.on_outcome)
        self.game.start()
        self.screen_name = "play"
        self.composing = ""
        pygame.key.stop_text_input()
        pygame.key.set_repeat()  # 스페이스바를 누르고 있어도 스윙이 반복되지 않게 한다.

    def finish_game(self):
        line = self.game.line
        entries = self.store.record(Entry(self.player, line.score, line.homers))
        self.ranked = rank_entries(entries)[:5]
        self.screen_name = "over"

    def on_outcome(self, kind):
        self.rumble(kind)
        self.sounds.outcome(kind)
        self.hitstop = cfg.HITSTOP.get(kind, 0)

    def rumble(self, kind):
        strength = cfg.RUMBLE.get(kind)
        if strength:
            for pad in self.pads.values():
                pad.rumble(*strength)

    def handle(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.VIDEORESIZE:
            self.layout()
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.paused = True
        elif event.type == pygame.WINDOWFOCUSGAINED:
            self.paused = False
        elif event.type == pygame.JOYDEVICEADDED:
            pad = pygame.joystick.Joystick(event.device_index)
            self.pads[pad.get_instance_id()] = pad
        elif event.type == pygame.JOYDEVICEREMOVED:
            self.pads.pop(event.instance_id, None)
        elif self.screen_name == "title":
            self.handle_title(event)
        elif self.screen_name == "play":
            self.handle_play(event)
        elif self.screen_name == "over":
            self.handle_over(event)

    def handle_title(self, event):
        if event.type == pygame.TEXTEDITING:
            self.composing = event.text
        elif event.type == pygame.TEXTINPUT:
            self.composing = ""
            self.name = (self.name + event.text)[:NAME_LIMIT]
        elif event.type == pygame.KEYDOWN and not self.composing:
            if event.key == pygame.K_BACKSPACE:
                self.name = self.name[:-1]
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.start_game()
            elif event.key == pygame.K_LEFT:
                self.side = "right"
            elif event.key == pygame.K_RIGHT:
                self.side = "left"
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = self.to_logical(event.pos)
            if ui.RIGHT_BOX.collidepoint(pos):
                self.side = "right"
            elif ui.LEFT_BOX.collidepoint(pos):
                self.side = "left"
            elif ui.START_BOX.collidepoint(pos):
                self.start_game()

    def handle_play(self, event):
        pressed = (
            (event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE)
            or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.stage.collidepoint(event.pos))
            or event.type == pygame.JOYBUTTONDOWN
        )
        if pressed:
            self.sounds.play("swing")
            self.game.swing()

    def handle_over(self, event):
        # 스윙 키를 연타하다 바로 재시작되지 않도록 스페이스바는 받지 않는다.
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.start_game()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if ui.retry_box(len(self.ranked)).collidepoint(self.to_logical(event.pos)):
                self.start_game()

    def process(self, dt_ms):
        """한 번의 입력 처리와 시간 진행."""
        if self.paused:
            pass
        elif self.hitstop > 0:
            self.hitstop -= dt_ms  # 맞는 순간 잠깐 정지
        else:
            self.game.update(dt_ms)
        for event in pygame.event.get():
            self.handle(event)
        if self.screen_name == "play" and self.game.phase == "over":
            self.finish_game()

    def draw(self):
        window = pygame.display.get_surface()
        window.fill(LETTERBOX)
        window.set_clip(self.stage)
        p = render.Painter(window, self.fonts, self.scale, self.stage.x, self.stage.y)
        render.draw_game(p, self.field, self.game)

        if self.screen_name == "title":
            caret_on = int(time.perf_counter() * 2) % 2 == 0
            ui.draw_title(p, self.name, self.composing, self.side, caret_on)
        elif self.screen_name == "over":
            ui.draw_over(p, self.game.line.score, self.game.line.homers, self.ranked, self.player)
        if self.paused and self.screen_name == "play":
            p.rounded(150, 430, 240, 60, 10, fill=render.BOARD, border=render.BOARD_LINE)
            p.text("일시정지", render.W / 2, 460, 24, render.TEXT)
        window.set_clip(None)

    def run(self):
        # 입력은 약 1ms마다 확인하고 그리기만 60FPS로 해서, 스윙 판정이 프레임 간격에 묶이지 않게 한다.
        last = time.perf_counter()
        last_draw = 0.0
        while self.running:
            now = time.perf_counter()
            self.process((now - last) * 1000)
            last = now
            if now - last_draw >= FRAME_S:
                last_draw = now
                self.draw()
                pygame.display.flip()
            pygame.time.wait(1)
        pygame.quit()


def main():
    App().run()
