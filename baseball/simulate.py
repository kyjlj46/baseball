"""실력대별 밸런스 시뮬레이션: uv run python -m baseball.simulate [경기 수]

sigma 는 사람의 타이밍 오차(ms), judge 는 볼/스트라이크 구분 정확도다.
구종과 무관하게 sigma 가 같다고 가정하므로 실제 플레이는 이 결과보다 어렵다.
"""
import random
import sys

from baseball import config as cfg
from baseball.game import Game

PLAYERS = (("고수", 25, 0.9), ("숙련", 45, 0.8), ("보통", 70, 0.7), ("초보", 100, 0.65))


def play_game(sigma: float, judge: float) -> int:
    game = Game()
    game.start()
    planned = None
    plan_for = None
    while game.phase != "over":
        game.update(20)
        if game.pitch is not None and game.pitch is not plan_for:
            plan_for = game.pitch
            sees_strike = game.pitch.in_zone if random.random() < judge else not game.pitch.in_zone
            planned = (
                game.pitch.arrive_at - cfg.SWING_CONTACT_MS + random.gauss(0, sigma)
                if sees_strike else None
            )
        if planned is not None and game.clock >= planned:
            game.swing(planned - game.clock)
            planned = None
    return game.line.score


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    games = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    print(f"밸런스 시뮬레이션 (각 {games}경기)")
    for label, sigma, judge in PLAYERS:
        scores = sorted(play_game(sigma, judge) for _ in range(games))
        over = lambda n: sum(s >= n for s in scores) / games * 100
        print(
            f"{label} sigma={sigma} judge={judge}: 평균 {sum(scores) / games:.1f}, "
            f"중앙값 {scores[games // 2]}, 5점+ {over(5):.1f}%, 10점+ {over(10):.1f}%, 20점+ {over(20):.1f}%"
        )


if __name__ == "__main__":
    main()
