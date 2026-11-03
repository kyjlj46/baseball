"""pygame 그리기. 게임 상태를 읽기만 하고 바꾸지 않는다. 좌표는 540x900 논리 픽셀."""
import math
import random
from pathlib import Path

import pygame
from pygame import gfxdraw

from baseball import config as cfg

W = 540
H = 900
HORIZON = 240
VP = (270, 300)  # 소실점
ZONE_X, ZONE_Y, ZONE_HW, ZONE_HH = 270, 640, 75, 90
RELEASE = (286, 268)  # 투수 손 위치
F0 = 0.1  # 릴리스 지점의 원근 배율
BALL_R = 13

SKY = (16, 28, 46)
STANDS = (28, 43, 61)
FENCE = (22, 64, 47)
GRASS = (47, 122, 72)
GRASS_DARK = (42, 110, 65)
DIRT = (169, 121, 76)
LINE = (242, 245, 239)
BOARD = (13, 20, 17)
BOARD_LINE = (49, 70, 58)
TEXT = (242, 245, 239)
MUTED = (169, 184, 174)
AMBER = (255, 200, 61)
RED = (255, 90, 79)
GREEN = (94, 224, 138)
OFF = (42, 58, 49)
JERSEY = (233, 237, 242)
JERSEY_LINE = (43, 79, 158)
PANTS = (214, 219, 226)
SKIN = (224, 180, 140)
HELMET = (31, 59, 122)
BAT = (201, 141, 77)
SHOE = (32, 36, 42)
WHITE = (255, 255, 255)

FONT_DIR = Path("C:/Windows/Fonts")
FONT_NAMES = "malgungothic,applesdgothicneo,notosanscjkkr,nanumgothic"


class Fonts:
    """한글 글꼴을 찾아 크기별로 캐시한다."""

    def __init__(self):
        self.fonts = {}
        self.rendered = {}

    def get(self, px: int, bold: bool) -> pygame.font.Font:
        key = (px, bold)
        if key not in self.fonts:
            path = FONT_DIR / ("malgunbd.ttf" if bold else "malgun.ttf")
            if path.exists():
                self.fonts[key] = pygame.font.Font(str(path), px)
            else:
                self.fonts[key] = pygame.font.SysFont(FONT_NAMES, px, bold=bold)
        return self.fonts[key]

    def render(self, text: str, px: int, color, bold: bool) -> pygame.Surface:
        key = (text, px, color, bold)
        surface = self.rendered.get(key)
        if surface is None:
            if len(self.rendered) > 500:
                self.rendered.clear()
            surface = self.get(px, bold).render(text, True, color)
            self.rendered[key] = surface
        return surface


class Painter:
    """논리 좌표로 안티앨리어싱 도형을 그린다."""

    def __init__(self, surface, fonts, scale=1.0, left=0, top=0):
        self.surface = surface
        self.fonts = fonts
        self.scale = scale
        self.left = left
        self.top = top
        self.dx = 0.0  # 화면 흔들림
        self.dy = 0.0
        self.mirror = False

    def pt(self, x, y):
        if self.mirror:
            x = W - x
        return (
            round((x + self.dx) * self.scale + self.left),
            round((y + self.dy) * self.scale + self.top),
        )

    def px(self, value):
        return max(1, round(value * self.scale))

    def circle(self, x, y, r, color):
        cx, cy = self.pt(x, y)
        radius = self.px(r)
        gfxdraw.filled_circle(self.surface, cx, cy, radius, color)
        gfxdraw.aacircle(self.surface, cx, cy, radius, color)

    def ring(self, x, y, r, width, color):
        cx, cy = self.pt(x, y)
        radius = self.px(r)
        pygame.draw.circle(self.surface, color, (cx, cy), radius, self.px(width))
        gfxdraw.aacircle(self.surface, cx, cy, radius, color)

    def polygon(self, points, color):
        pts = [self.pt(x, y) for x, y in points]
        gfxdraw.filled_polygon(self.surface, pts, color)
        gfxdraw.aapolygon(self.surface, pts, color)

    def line(self, x1, y1, x2, y2, width, color):
        """끝이 둥근 굵은 선."""
        length = math.hypot(x2 - x1, y2 - y1)
        half = width / 2
        if length > 0:
            nx = -(y2 - y1) / length * half
            ny = (x2 - x1) / length * half
            self.polygon(
                [(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)],
                color,
            )
        self.circle(x1, y1, half, color)
        self.circle(x2, y2, half, color)

    def hairline(self, x1, y1, x2, y2, color):
        gfxdraw.line(self.surface, *self.pt(x1, y1), *self.pt(x2, y2), color)

    def arc_points(self, x, y, r, start, end, steps=24):
        return [
            (x + math.cos(start + (end - start) * i / steps) * r,
             y + math.sin(start + (end - start) * i / steps) * r)
            for i in range(steps + 1)
        ]

    def rect(self, x, y, w, h, color):
        left, top = self.pt(x, y)
        pygame.draw.rect(self.surface, color, (left, top, self.px(w), self.px(h)))

    def outline(self, x, y, w, h, width, color):
        left, top = self.pt(x, y)
        pygame.draw.rect(self.surface, color, (left, top, self.px(w), self.px(h)), self.px(width))

    def rounded(self, x, y, w, h, r, fill=None, border=None, border_width=1):
        left, top = self.pt(x, y)
        box = (left, top, self.px(w), self.px(h))
        if fill:
            pygame.draw.rect(self.surface, fill, box, border_radius=self.px(r))
        if border:
            pygame.draw.rect(self.surface, border, box, self.px(border_width), border_radius=self.px(r))

    def text(self, value, x, y, size, color, align="center", bold=True):
        image = self.fonts.render(value, self.px(size), color, bold)
        px, py = self.pt(x, y)
        box = image.get_rect()
        box.centery = py
        if align == "left":
            box.left = px
        elif align == "right":
            box.right = px
        else:
            box.centerx = px
        self.surface.blit(image, box)
        return box


def ball_at(pitch, progress):
    """진행도에 따른 공의 화면 위치와 반지름."""
    p = progress
    f = 1 / (1 + (1 - p) * (1 / F0 - 1))
    t = pitch.type
    rx = (RELEASE[0] - VP[0]) / F0
    ry = (RELEASE[1] - VP[1]) / F0
    tx = ZONE_X + pitch.nx * ZONE_HW - VP[0]
    ty = ZONE_Y + pitch.ny * ZONE_HH - VP[1]

    # 변화량은 (1-p)에 비례해 도착 시점에 0이 되므로 공은 항상 표시된 위치에 꽂힌다.
    wx = rx + (tx - rx) * p + t.break_x * pitch.break_sign * (1 - p)
    wy = ry + (ty - ry) * p + t.break_y * (1 - p)
    if t.wobble:
        wx += math.sin(p * 21) * t.wobble * (1 - p)
        wy += math.cos(p * 17) * t.wobble * (1 - p)
    if t.zigzag:
        wx += math.sin(p * math.pi * 5) * t.zigzag * (1 - p)

    return VP[0] + wx * f, VP[1] + wy * f, max(2, BALL_R * f)


def build_field(size, fonts, scale):
    """움직이지 않는 경기장은 한 번만 그려 재사용한다."""
    surface = pygame.Surface(size)
    p = Painter(surface, fonts, scale)

    p.rect(0, 0, W, HORIZON, SKY)
    p.rect(0, 170, W, HORIZON - 170 - 22, STANDS)
    for x in range(6, W, 14):
        for y in range(178, HORIZON - 26, 9):
            color = (93, 111, 133) if (x * 7 + y * 13) % 5 == 0 else (52, 70, 91)
            p.circle(x + (y % 2) * 5, y, 2, color)
    p.rect(0, HORIZON - 22, W, 22, FENCE)

    p.rect(0, HORIZON, W, H - HORIZON, GRASS)
    for i in (0, 2, 4):
        y0 = HORIZON + i * i * 22
        y1 = HORIZON + (i + 1) * (i + 1) * 22
        p.rect(0, y0, W, y1 - y0, GRASS_DARK)

    # 내야 흙과 파울 라인
    p.polygon([(270, 262), (W + 150, 800), (W + 150, H), (-150, H), (-150, 800)], DIRT)
    p.polygon([(270, 300), (430, 480), (270, 650), (110, 480)], GRASS)
    left, top = p.pt(228, 321)
    pygame.draw.ellipse(surface, DIRT, (left, top, p.px(84), p.px(22)))

    p.line(270, 800, -80, 430, 4, LINE)
    p.line(270, 800, 620, 430, 4, LINE)
    p.polygon([(222, 782), (318, 782), (318, 800), (270, 824), (222, 800)], LINE)
    return surface


def draw_pitcher(p, game):
    x, y = 270, 330
    t = 0.0
    if game.phase == "windup":
        t = min(1.0, game.phase_elapsed / cfg.WINDUP_MS)
    elif game.phase in ("flight", "result"):
        t = 1.0

    lift = math.sin(min(1.0, t * 1.4) * math.pi) * 16
    p.line(x - 6, y - 26, x - 8, y, 6, PANTS)
    p.line(x + 6, y - 26, x + 9, y - lift, 6, PANTS)
    p.line(x, y - 52, x, y - 26, 15, JERSEY)

    # 팔은 뒤로 젖혔다가 릴리스 지점에서 앞으로 나온다.
    angle = -0.3 - (t / 0.8) * 2.6 if t < 0.8 else -2.9 + ((t - 0.8) / 0.2) * 1.9
    hx = x + 8 + math.cos(angle) * 22
    hy = y - 50 + math.sin(angle) * 22
    p.line(x + 8, y - 50, hx, hy, 5, JERSEY)
    p.line(x - 8, y - 50, x - 15, y - 34, 5, JERSEY)
    p.circle(x, y - 64, 8, SKIN)
    p.polygon(p.arc_points(x, y - 66, 8, math.pi, math.pi * 2), HELMET)
    if t < 0.85:
        p.circle(hx, hy, 3, WHITE)


def draw_zone(p, game):
    left = ZONE_X - ZONE_HW
    top = ZONE_Y - ZONE_HH
    width = ZONE_HW * 2
    height = ZONE_HH * 2
    for i in (1, 2):
        grid = (255, 255, 255, 56)
        p.hairline(left + width * i / 3, top, left + width * i / 3, top + height, grid)
        p.hairline(left, top + height * i / 3, left + width, top + height * i / 3, grid)
    p.outline(left, top, width, height, 2, (230, 233, 230))

    # 스트라이크는 채운 원, 볼은 빈 원으로 표시한다.
    for mark in game.marks:
        x = ZONE_X + mark.nx * ZONE_HW
        y = ZONE_Y + mark.ny * ZONE_HH
        if mark.strike:
            p.circle(x, y, BALL_R, RED)
            p.text(str(mark.n), x, y, 14, WHITE)
        else:
            p.circle(x, y, BALL_R, (0, 0, 0, 115))
            p.ring(x, y, BALL_R, 3, GREEN)
            p.text(str(mark.n), x, y, 14, GREEN)


def bat_angle(t):
    hit = cfg.SWING_CONTACT_MS / cfg.SWING_TOTAL_MS
    if t <= 0:
        return -2.25
    if t < hit:
        return -2.25 + t / hit * 2.25
    if t < 1:
        return (t - hit) / (1 - hit) * 1.1
    return 1.1


def draw_batter(p, game):
    elapsed = game.clock - game.swing_at
    t = min(1.5, max(0.0, elapsed / cfg.SWING_TOTAL_MS))
    swinging = 0 < t < 1.5

    # 포수 시점에서 우타자는 화면 왼쪽, 좌타자는 화면 오른쪽에 선다.
    p.mirror = game.side == "left"

    twist = min(1.0, t * 2) * 14 if swinging else 0
    hip_x = 112 + twist * 0.4
    hip_y = 690
    shoulder_x = 118 + twist
    shoulder_y = 575
    hand_x = 164 + twist
    hand_y = 610 if swinging else 590

    p.line(hip_x - 14, hip_y, 78, 815, 24, PANTS)
    p.line(hip_x + 14, hip_y, 158 + twist * 0.5, 815, 24, PANTS)
    p.line(78, 815, 66, 822, 18, SHOE)
    p.line(158 + twist * 0.5, 815, 170 + twist * 0.5, 822, 18, SHOE)

    p.line(shoulder_x, shoulder_y + 10, hip_x, hip_y - 8, 58, JERSEY)
    p.line(shoulder_x, shoulder_y - 16, hip_x, hip_y - 10, 5, JERSEY_LINE)

    p.line(shoulder_x - 26, shoulder_y, hand_x, hand_y, 16, JERSEY)
    p.line(shoulder_x + 24, shoulder_y, hand_x, hand_y + 4, 16, JERSEY)

    angle = bat_angle(t) if swinging else -2.25
    past_contact = swinging and t >= cfg.SWING_CONTACT_MS / cfg.SWING_TOTAL_MS
    length = 170 - (t - 0.27) * 60 if past_contact else 170
    ca, sa = math.cos(angle), math.sin(angle)
    p.line(hand_x, hand_y, hand_x + ca * length * 0.5, hand_y + sa * length * 0.5, 8, BAT)
    p.line(hand_x + ca * length * 0.5, hand_y + sa * length * 0.5, hand_x + ca * length, hand_y + sa * length, 14, BAT)
    p.circle(hand_x, hand_y, 11, SKIN)

    p.circle(shoulder_x + 4, 530, 30, SKIN)
    p.polygon(p.arc_points(shoulder_x + 4, 526, 32, math.pi * 0.95, math.pi * 2.1), HELMET)
    p.mirror = False


def draw_ball_sprite(p, x, y, r):
    p.circle(x, y, r, WHITE)
    if r > 5:
        for points in (
            p.arc_points(x - r * 1.05, y, r * 0.8, -0.8, 0.8, 8),
            p.arc_points(x + r * 1.05, y, r * 0.8, math.pi - 0.8, math.pi + 0.8, 8),
        ):
            pygame.draw.aalines(p.surface, RED, False, [p.pt(a, b) for a, b in points])


FLY_TARGET = {  # dx, y, arc
    "single": (150, 270, 70),
    "double": (245, 235, 110),
    "homer": (90, 110, 150),
    "out": (70, 285, 140),
    "foul": (330, 480, 180),
}


def draw_ball(p, game):
    pitch = game.pitch
    if pitch is None:
        return

    if game.phase == "flight":
        u = (game.clock - pitch.start_at) / pitch.flight_ms
        if pitch.type.ghost and 0.25 < u < 0.85:
            return
        x, y, r = ball_at(pitch, game.pitch_progress())
        draw_ball_sprite(p, x, y, r)
        return

    if game.phase != "result" or game.outcome is None:
        return
    fly = FLY_TARGET.get(game.outcome.kind)
    if fly is None:
        # 치지 못한 공은 도착 위치에 멈추고 테두리를 표시한다.
        x, y, r = ball_at(pitch, 1)
        p.ring(x, y, r + 5, 3, AMBER)
        return
    fx, fy, fr = ball_at(pitch, pitch.contact_progress)
    t = min(1.0, game.phase_elapsed / 900)
    ease = 1 - (1 - t) ** 2
    x = fx + (ZONE_X + fly[0] * pitch.fly_dir - fx) * ease
    y = fy + (fly[1] - fy) * ease - math.sin(t * math.pi) * fly[2]
    draw_ball_sprite(p, x, y, max(2.5, fr * (1 - ease * 0.8)))


def dots(p, label, x, y, filled, total, color):
    p.text(label, x, y, 16, MUTED)
    for i in range(total):
        p.circle(x + 24 + i * 22, y, 8, color if i < filled else OFF)


def draw_bases(p, bases):
    cx, cy = 148, 95
    half = 14
    for (x, y), occupied in zip(((cx + 24, cy), (cx, cy - 24), (cx - 24, cy)), bases):
        p.polygon([(x, y - half), (x + half, y), (x, y + half), (x - half, y)], AMBER if occupied else OFF)


def draw_board(p, game):
    line = game.line
    p.rounded(10, 10, W - 20, 150, 10, fill=BOARD, border=BOARD_LINE, border_width=2)

    p.text("득점", 66, 34, 15, MUTED)
    p.text(str(line.score), 66, 78, 52, AMBER)
    p.text(f"홈런 {line.homers}", 66, 130, 16, TEXT)
    draw_bases(p, line.bases)

    color = TEXT
    sub = ""
    if game.outcome and game.phase == "result":
        main = game.outcome.text
        kind = game.outcome.kind
        if kind in ("homer", "double", "single"):
            color = AMBER
        elif kind == "ball":
            color = GREEN
        else:
            color = RED
        sub = f"{game.pitch.type.name} {game.pitch.type.kmh}km/h"
    elif game.phase == "over":
        main = "경기 종료"
    else:
        main = f"{line.strikes} 스트라이크"

    p.text(f"LEVEL {game.level}", 280, 34, 16, MUTED)
    p.text(main, 280, 82, 28 if len(main) >= 5 else 38, color)
    if sub:
        p.text(sub, 280, 130, 16, MUTED, bold=False)

    dots(p, "B", 386, 48, line.balls, 3, GREEN)
    dots(p, "S", 386, 85, line.strikes, 2, AMBER)
    dots(p, "O", 386, 122, line.outs, 2, RED)


def shake_amount(game):
    if game.phase != "result" or game.outcome is None:
        return 0.0
    peak = cfg.SHAKE.get(game.outcome.kind, 0)
    return peak * max(0.0, 1 - game.phase_elapsed / 450)


def draw_game(p, field, game):
    s = shake_amount(game)
    p.dx = (random.random() - 0.5) * s * 2 if s else 0.0
    p.dy = (random.random() - 0.5) * s * 2 if s else 0.0

    p.surface.blit(field, p.pt(0, 0))
    draw_pitcher(p, game)
    draw_zone(p, game)
    draw_batter(p, game)
    draw_ball(p, game)
    p.dx = p.dy = 0.0

    draw_board(p, game)
    if game.pitches_thrown <= 3 and game.phase not in ("idle", "over"):
        p.text("스페이스바, 클릭 또는 터치로 스윙", W / 2, 870, 16, TEXT, bold=False)
