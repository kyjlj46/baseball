"""시작 패널과 경기 종료 패널. 좌표는 render.py 와 같은 논리 픽셀."""
import pygame

from baseball.render import MUTED, TEXT

PANEL = (20, 33, 27)
PANEL_LINE = (47, 69, 57)
FIELD_BG = (11, 20, 16)
ACCENT = (255, 200, 61)
ACCENT_INK = (35, 26, 0)

X = 80
WIDTH = 380
INNER_X = X + 22
INNER_W = WIDTH - 44

NAME_BOX = pygame.Rect(INNER_X, 395, INNER_W, 42)
RIGHT_BOX = pygame.Rect(INNER_X, 470, INNER_W // 2 - 4, 44)
LEFT_BOX = pygame.Rect(INNER_X + INNER_W // 2 + 4, 470, INNER_W // 2 - 4, 44)
START_BOX = pygame.Rect(INNER_X, 532, INNER_W, 48)

ROW_H = 32
RANK_Y = 392


def retry_box(rows: int) -> pygame.Rect:
    return pygame.Rect(INNER_X, RANK_Y + rows * ROW_H + 44, INNER_W, 48)


def draw_button(p, box, label):
    p.rounded(*box, 8, fill=ACCENT)
    p.text(label, box.centerx, box.centery, 17, ACCENT_INK)


def draw_title(p, name, composing, side, caret_on):
    p.rounded(X, 250, WIDTH, 380, 14, fill=PANEL, border=PANEL_LINE)
    p.text("풀스윙 야구", INNER_X, 285, 30, ACCENT, "left")
    p.text("날아오는 공을 타이밍에 맞춰 치세요.", INNER_X, 322, 15, MUTED, "left", bold=False)
    p.text("3아웃이 되면 경기가 끝납니다.", INNER_X, 345, 15, MUTED, "left", bold=False)

    p.text("닉네임", INNER_X, 380, 14, MUTED, "left", bold=False)
    p.rounded(*NAME_BOX, 8, fill=FIELD_BG, border=ACCENT)
    shown = name + composing
    x = NAME_BOX.x + 12
    if shown:
        box = p.text(shown, x, NAME_BOX.centery, 17, TEXT, "left", bold=False)
        x += box.width / p.scale
    else:
        p.text("선수", x, NAME_BOX.centery, 17, MUTED, "left", bold=False)
    if caret_on:
        p.rect(x + 1, NAME_BOX.y + 10, 2, NAME_BOX.h - 20, TEXT)

    p.text("타석 (좌우 방향키)", INNER_X, 455, 14, MUTED, "left", bold=False)
    for box, value, label in ((RIGHT_BOX, "right", "우타석"), (LEFT_BOX, "left", "좌타석")):
        selected = side == value
        p.rounded(*box, 8, fill=ACCENT if selected else None, border=ACCENT if selected else PANEL_LINE)
        p.text(label, box.centerx, box.centery, 16, ACCENT_INK if selected else TEXT, bold=selected)

    draw_button(p, START_BOX, "플레이 볼 (Enter)")
    p.text("스페이스바, 클릭 또는 터치로 스윙", X + WIDTH / 2, 603, 13, MUTED, bold=False)


def draw_over(p, runs, homers, ranked, my_name):
    rows = len(ranked)
    button = retry_box(rows)
    p.rounded(X, 240, WIDTH, button.bottom + 22 - 240, 14, fill=PANEL, border=PANEL_LINE)
    p.text("경기 종료", INNER_X, 275, 24, ACCENT, "left")
    p.text(f"{runs}점 · 홈런 {homers}개", INNER_X, 318, 24, TEXT, "left")
    p.text("오늘의 랭킹", INNER_X, 368, 15, MUTED, "left")

    for i, (rank, entry) in enumerate(ranked):
        y = RANK_Y + i * ROW_H + ROW_H / 2
        mine = entry.name == my_name
        color = ACCENT if mine else TEXT
        p.text(str(rank), INNER_X, y, 15, MUTED, "left", bold=False)
        p.text(entry.name, INNER_X + 32, y, 15, color, "left", bold=mine)
        p.text(f"{entry.runs}점 · 홈런 {entry.homers}", INNER_X + INNER_W, y, 15, color, "right", bold=mine)
        p.hairline(INNER_X, y + ROW_H / 2, INNER_X + INNER_W, y + ROW_H / 2, PANEL_LINE)

    p.text("매일 0시에 초기화 · 이 PC에만 저장", X + WIDTH / 2, RANK_Y + rows * ROW_H + 22, 13, MUTED, bold=False)
    draw_button(p, button, "다시 하기 (Enter)")
