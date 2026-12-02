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

    def ellipse_points(self, x, y, rx, ry, steps=28):
        return [(x + math.cos(i * math.tau / steps) * rx, y + math.sin(i * math.tau / steps) * ry)
                for i in range(steps)]

    def ellipse(self, x, y, rx, ry, color):
        self.polygon(self.ellipse_points(x, y, rx, ry), color)

    def soft_ring(self, x, y, r, width, color):
        """반투명 고리. color 에 알파를 넣을 수 있다."""
        cx, cy = self.pt(x, y)
        base = self.px(r)
        for i in range(self.px(width)):
            gfxdraw.aacircle(self.surface, cx, cy, base + i, color)

    def overlay(self, color, alpha):
        layer = pygame.Surface((self.px(W), self.px(H)), pygame.SRCALPHA)
        layer.fill((*color, max(0, min(255, int(alpha)))))
        self.surface.blit(layer, (self.left, self.top))

    def image(self, surface, x, y):
        box = surface.get_rect(center=self.pt(x, y))
        self.surface.blit(surface, box)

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
    left, top = p.pt(214, 346)
    pygame.draw.ellipse(surface, DIRT, (left, top, p.px(96), p.px(26)))

    p.line(270, 800, -80, 430, 4, LINE)
    p.line(270, 800, 620, 430, 4, LINE)
    p.polygon([(222, 782), (318, 782), (318, 800), (270, 824), (222, 800)], LINE)
    return surface


PITCHER_SCALE = 1.35
# 릴리스 순간 손이 RELEASE 에 오도록 투수 발 위치를 정한다.
PITCHER_FEET = (RELEASE[0] - 19.9 * PITCHER_SCALE, RELEASE[1] + 68.5 * PITCHER_SCALE)

DODGER = (0, 90, 156)
DODGER_DARK = (0, 58, 112)
HAIR = (24, 20, 20)
EYE = (30, 24, 22)
SKIN_OHTANI = (238, 198, 160)
SKIN_PARK = (214, 164, 120)

ASSET_DIR = Path(__file__).resolve().parent.parent / "assets"
_photo_src = {}
_photo_cut = {}


def face_photo(key, diameter):
    """assets/<key>.png|jpg 가 있으면 원형으로 잘라 돌려준다. 없으면 None."""
    if key not in _photo_src:
        _photo_src[key] = None
        for ext in ("png", "jpg", "jpeg", "webp", "bmp"):
            path = ASSET_DIR / f"{key}.{ext}"
            if path.exists():
                try:
                    _photo_src[key] = pygame.image.load(str(path))
                except pygame.error:
                    pass
                break
    src = _photo_src[key]
    if src is None or diameter < 2:
        return None
    cache_key = (key, diameter)
    if cache_key not in _photo_cut:
        w, h = src.get_size()
        side = min(w, h)
        # 인물 사진은 얼굴이 위쪽에 있으므로 세로로 긴 사진은 위에서 1/4 지점부터 자른다.
        square = src.subsurface(((w - side) // 2, (h - side) // 4, side, side))
        face = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
        face.blit(pygame.transform.smoothscale(square.convert(), (diameter, diameter)), (0, 0))
        mask = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (diameter // 2, diameter // 2), diameter // 2)
        face.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        _photo_cut[cache_key] = face
    return _photo_cut[cache_key]


def draw_face(p, cx, cy, r, who, look):
    """who: "ohtani" 또는 "park". look: 얼굴이 향하는 쪽 (+1 오른쪽, -1 왼쪽)."""
    key = cfg.BATTER["photo"] if who == "ohtani" else cfg.PITCHER["photo"]
    photo = face_photo(key, p.px(r * 2))
    if photo is not None:
        p.image(photo, cx, cy)
        return

    o = look * r * 0.16  # 3/4 각도: 이목구비를 보는 쪽으로 민다.
    if who == "ohtani":
        skin, rx, ry = SKIN_OHTANI, 0.86, 1.1
    else:
        skin, rx, ry = SKIN_PARK, 0.98, 1.02
    shade = tuple(max(0, c - 28) for c in skin)

    p.circle(cx - look * r * 0.8, cy + r * 0.05, r * 0.22, shade)  # 귀
    p.ellipse(cx, cy, r * rx, r * ry, skin)
    p.ellipse(cx - look * r * 0.55, cy + r * 0.1, r * 0.25, r * 0.6, (*shade, 90))  # 옆얼굴 음영

    eye_y = cy - r * 0.08
    for side in (-1, 1):
        ex = cx + o + side * r * 0.34
        squash = 0.8 if side == -look else 1.0  # 먼 쪽 눈은 좁게
        if who == "ohtani":
            # 크고 또렷한 눈, 일자로 곧은 눈썹
            p.ellipse(ex, eye_y, r * 0.15 * squash, r * 0.1, WHITE)
            p.circle(ex + look * r * 0.03, eye_y, r * 0.08, EYE)
            p.line(ex - r * 0.17, eye_y - r * 0.24, ex + r * 0.17, eye_y - r * 0.27, r * 0.08, HAIR)
        else:
            # 가늘고 날카로운 눈, 굵고 진한 눈썹
            p.ellipse(ex, eye_y, r * 0.15 * squash, r * 0.055, EYE)
            p.line(ex - side * r * 0.18, eye_y - r * 0.2, ex + side * r * 0.18, eye_y - r * 0.28,
                   r * 0.12, HAIR)

    # 코
    p.polygon([(cx + o + look * r * 0.02, cy - r * 0.02), (cx + o + look * r * 0.14, cy + r * 0.3),
               (cx + o - look * r * 0.06, cy + r * 0.32)], shade)

    mouth_y = cy + r * 0.55
    if who == "ohtani":
        # 활짝 웃는 입
        mc = (cx + o, mouth_y - r * 0.12)
        p.polygon(p.arc_points(*mc, r * 0.3, 0.12 * math.pi, 0.88 * math.pi, 10), (120, 40, 40))
        p.polygon(p.arc_points(*mc, r * 0.26, 0.2 * math.pi, 0.8 * math.pi, 10)[:6] + [mc], WHITE)
        p.polygon(p.arc_points(*mc, r * 0.26, 0.2 * math.pi, 0.8 * math.pi, 10)[5:] + [mc], WHITE)
        for side in (-1, 1):
            p.circle(cx + o + side * r * 0.5, cy + r * 0.28, r * 0.12, (240, 150, 140, 70))  # 볼터치
    else:
        # 굳게 다문 입과 수염 자국, 각진 턱
        p.ellipse(cx + o * 0.6, cy + r * 0.72, r * 0.62, r * 0.32, (60, 50, 50, 55))
        p.line(cx + o - r * 0.24, mouth_y, cx + o + r * 0.24, mouth_y - r * 0.03, max(1.0, r * 0.07), (110, 60, 50))

    # 구레나룻
    p.polygon([(cx - look * r * 0.62, cy - r * 0.7), (cx - look * r * 0.82, cy - r * 0.45),
               (cx - look * r * 0.7, cy + r * 0.05), (cx - look * r * 0.55, cy - r * 0.35)], HAIR)


def draw_pitcher(p, game):
    t = 0.0
    if game.phase == "windup":
        t = min(1.0, game.phase_elapsed / cfg.WINDUP_MS)
    elif game.phase in ("flight", "result"):
        t = 1.0

    bx, by = PITCHER_FEET
    k = PITCHER_SCALE

    def at(dx, dy):
        return bx + dx * k, by + dy * k

    lift = math.sin(min(1.0, t * 1.4) * math.pi) * 16
    p.line(*at(-6, -26), *at(-8, 0), 6 * k, PANTS)
    p.line(*at(6, -26), *at(9, -lift), 6 * k, PANTS)
    p.line(*at(-8, 0), *at(-12, 2), 5 * k, SHOE)
    p.line(*at(0, -52), *at(0, -26), 15 * k, JERSEY)
    p.text(str(cfg.PITCHER["number"]), *at(0, -40), max(7, round(7 * k)), DODGER)

    # 팔은 뒤로 젖혔다가 릴리스 지점에서 앞으로 나온다.
    angle = -0.3 - (t / 0.8) * 2.6 if t < 0.8 else -2.9 + ((t - 0.8) / 0.2) * 1.9
    hx, hy = at(8 + math.cos(angle) * 22, -50 + math.sin(angle) * 22)
    p.line(*at(8, -50), hx, hy, 5 * k, JERSEY)
    p.line(*at(-8, -50), *at(-15, -34), 5 * k, JERSEY)
    p.circle(*at(-16, -32), 4.5 * k, (120, 70, 40))  # 글러브
    p.circle(hx, hy, 2.5 * k, SKIN_PARK)

    fx, fy = at(0, -64)
    draw_face(p, fx, fy, 8 * k, "park", 1)
    # 모자 (챙은 앞쪽)
    p.polygon(p.arc_points(fx, fy - 3.5 * k, 8.6 * k, math.pi * 1.02, math.pi * 1.98, 14), DODGER)
    p.ellipse(fx + 2 * k, fy - 4 * k, 8.5 * k, 1.6 * k, DODGER_DARK)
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


def draw_swing_trail(p, hand_x, hand_y, t, length):
    """방망이가 지나간 자리에 잔상을 남긴다."""
    if not 0.02 < t < 0.75:
        return
    fade = 1 - max(0.0, t - 0.35) / 0.4
    steps = 7
    for i in range(steps):
        a0 = bat_angle(max(0.0, t - (i + 1) * 0.03))
        a1 = bat_angle(max(0.0, t - i * 0.03))
        alpha = int(150 * (1 - i / steps) * fade)
        if alpha <= 0 or a0 == a1:
            continue
        p.polygon([
            (hand_x + math.cos(a0) * length * 0.35, hand_y + math.sin(a0) * length * 0.35),
            (hand_x + math.cos(a0) * length * 1.05, hand_y + math.sin(a0) * length * 1.05),
            (hand_x + math.cos(a1) * length * 1.05, hand_y + math.sin(a1) * length * 1.05),
            (hand_x + math.cos(a1) * length * 0.35, hand_y + math.sin(a1) * length * 0.35),
        ], (255, 250, 230, alpha))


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
    p.line(hip_x - 10, hip_y + 40, 80, 790, 4, DODGER)  # 바지 줄무늬
    p.line(78, 815, 66, 822, 18, SHOE)
    p.line(158 + twist * 0.5, 815, 170 + twist * 0.5, 822, 18, SHOE)

    p.line(shoulder_x, shoulder_y + 10, hip_x, hip_y - 8, 58, JERSEY)
    p.line(shoulder_x - 10, shoulder_y - 16, hip_x - 10, hip_y - 10, 3, DODGER)
    p.text(str(cfg.BATTER["number"]), shoulder_x + 12, 630, 24, DODGER)

    p.line(shoulder_x - 26, shoulder_y, hand_x, hand_y, 16, JERSEY)
    p.line(shoulder_x + 24, shoulder_y, hand_x, hand_y + 4, 16, JERSEY)

    angle = bat_angle(t) if swinging else -2.25
    past_contact = swinging and t >= cfg.SWING_CONTACT_MS / cfg.SWING_TOTAL_MS
    length = 170 - (t - 0.27) * 60 if past_contact else 170
    if swinging:
        draw_swing_trail(p, hand_x, hand_y, t, length)
    ca, sa = math.cos(angle), math.sin(angle)
    p.line(hand_x, hand_y, hand_x + ca * length * 0.5, hand_y + sa * length * 0.5, 8, BAT)
    p.line(hand_x + ca * length * 0.5, hand_y + sa * length * 0.5, hand_x + ca * length, hand_y + sa * length, 14, BAT)
    p.circle(hand_x, hand_y, 11, (40, 40, 48))  # 배팅 장갑

    head_x, head_y = shoulder_x + 4, 530
    draw_face(p, head_x, head_y, 30, "ohtani", 1)
    # 헬멧: 정수리를 덮고 뒤쪽 귀덮개, 앞쪽 챙
    p.polygon(p.arc_points(head_x, head_y - 13, 33, math.pi * 0.98, math.pi * 2.02, 24), DODGER)
    p.polygon([(head_x - 33, head_y - 15), (head_x - 14, head_y - 15), (head_x - 17, head_y + 16),
               (head_x - 30, head_y + 14)], DODGER)
    p.ellipse(head_x + 20, head_y - 15, 22, 4.5, DODGER_DARK)
    p.ellipse(head_x - 6, head_y - 36, 10, 4, (90, 150, 210, 120))  # 헬멧 광택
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
        progress = game.pitch_progress()
        for i in range(4, 0, -1):  # 공의 잔상
            q = progress - i * 0.025
            if q > 0:
                gx, gy, gr = ball_at(pitch, q)
                p.circle(gx, gy, gr * (1 - i * 0.12), (255, 255, 255, 70 - i * 14))
        x, y, r = ball_at(pitch, progress)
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
    elapsed = game.phase_elapsed
    tint = AMBER if game.outcome.kind == "homer" else WHITE
    for i in range(7, 0, -1):  # 맞은 공의 꼬리
        if elapsed - i * 16 > 0:
            gx, gy, gr = hit_ball_pos(game, fly, elapsed - i * 16)
            p.circle(gx, gy, gr * (1 - i * 0.08), (*tint, 150 - i * 18))
    draw_ball_sprite(p, *hit_ball_pos(game, fly, elapsed))


def hit_ball_pos(game, fly, elapsed):
    pitch = game.pitch
    fx, fy, fr = ball_at(pitch, pitch.contact_progress)
    t = min(1.0, elapsed / 900)
    ease = 1 - (1 - t) ** 2
    x = fx + (ZONE_X + fly[0] * pitch.fly_dir - fx) * ease
    y = fy + (fly[1] - fy) * ease - math.sin(t * math.pi) * fly[2]
    return x, y, max(2.5, fr * (1 - ease * 0.8))


IMPACT_POWER = {"foul": 0.5, "out": 0.75, "single": 0.95, "double": 1.25, "homer": 1.7}
FLASH = {"foul": 25, "out": 45, "single": 70, "double": 95, "homer": 130}
CALLOUT = {"homer": ("HOME RUN!", 56, AMBER), "double": ("2루타!", 56, AMBER), "single": ("안타!", 50, WHITE)}


def draw_impact(p, game):
    """맞는 순간의 섬광, 충격파, 파편."""
    if game.phase != "result" or game.outcome is None or game.outcome.kind not in IMPACT_POWER:
        return
    power = IMPACT_POWER[game.outcome.kind]
    cx, cy, _ = ball_at(game.pitch, game.pitch.contact_progress)
    e = game.phase_elapsed

    # 충격파 고리 두 겹
    for delay, width in ((0, 6), (70, 3)):
        life = 380 + 120 * power
        k = (e - delay) / life
        if 0 <= k < 1:
            r = 14 + (1 - (1 - k) ** 2) * (80 + 90 * power)
            p.soft_ring(cx, cy, r, width * (1 - k) + 1, (255, 236, 170, int(230 * (1 - k))))

    # 파편 (투구마다 같은 무늬가 나오도록 시드 고정)
    rnd = random.Random(game.pitches_thrown * 7919 + 13)
    life = 380 + 220 * power
    k = e / life
    if k < 1:
        for _ in range(int(10 + 12 * power)):
            a = rnd.uniform(0, math.tau)
            speed = rnd.uniform(0.25, 0.75) * power
            hot = rnd.random() < 0.5
            d = 10 + speed * e * (1 - k * 0.45)
            x = cx + math.cos(a) * d
            y = cy + math.sin(a) * d + 0.00025 * e * e
            tail = (6 + 18 * power) * (1 - k)
            color = (255, 255, 220) if hot else (255, 190, 80)
            p.line(x - math.cos(a) * tail, y - math.sin(a) * tail, x, y,
                   1 + 3 * (1 - k), (*color, int(255 * (1 - k))))

    # 맞는 순간의 별 모양 섬광
    if e < 170:
        k = 1 - e / 170
        size = (36 + 46 * power) * (0.55 + 0.45 * k)
        star = []
        for i in range(16):
            a = i * math.pi / 8 + 0.3
            rr = size if i % 2 == 0 else size * 0.28
            star.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        p.polygon(star, (255, 240, 170, int(235 * k)))
        p.circle(cx, cy, size * 0.32, (255, 255, 255, int(255 * k)))


def draw_callout(p, game):
    """안타, 2루타, 홈런을 화면 가운데에 크게 꽂는다."""
    if game.phase != "result" or game.outcome is None or game.outcome.kind not in CALLOUT:
        return
    text, base, color = CALLOUT[game.outcome.kind]
    e = game.phase_elapsed
    fade = min(1.0, (cfg.RESULT_MS - e) / 300)
    if fade <= 0:
        return
    pop = 1 + 0.45 * math.exp(-e / 60) * math.cos(min(e, 300) / 45)  # 쾅 커졌다가 튕기며 자리 잡는다.
    size = max(8, round(base * max(0.6, pop)))
    y = 430 - (1 - fade) * 20
    for ox, oy in ((-3, 0), (3, 0), (0, -3), (0, 4), (3, 4), (-3, 4)):
        p.text(text, W / 2 + ox, y + oy, size, (20, 14, 0))
    p.text(text, W / 2, y, size, color)


def draw_nameplates(p, game):
    tag = f"투수  {cfg.PITCHER['name']}  #{cfg.PITCHER['number']}"
    p.rounded(330, 296, 160, 26, 6, fill=BOARD, border=DODGER, border_width=1)
    p.text(tag, 410, 309, 13, TEXT)

    tag = f"타자  {cfg.BATTER['name']}  #{cfg.BATTER['number']}"
    x = W - 206 if game.side == "right" else 16
    p.rounded(x, 824, 190, 28, 6, fill=BOARD, border=DODGER, border_width=1)
    p.text(tag, x + 95, 838, 14, TEXT)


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
    draw_impact(p, game)
    p.dx = p.dy = 0.0

    if game.phase == "result" and game.outcome and game.outcome.kind in FLASH:
        e = game.phase_elapsed
        if e < 120:
            p.overlay(WHITE, FLASH[game.outcome.kind] * (1 - e / 120))

    if game.phase != "idle":
        draw_nameplates(p, game)
    draw_board(p, game)
    draw_callout(p, game)
    if game.pitches_thrown <= 3 and game.phase not in ("idle", "over"):
        p.text("스페이스바, 클릭 또는 터치로 스윙", W / 2, 870, 16, TEXT, bold=False)
