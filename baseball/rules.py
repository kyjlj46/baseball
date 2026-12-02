"""화면과 무관한 순수 규칙. pygame 없이 테스트할 수 있다."""
from dataclasses import dataclass, replace
from typing import Callable

from baseball import config as cfg

Rng = Callable[[], float]
Bases = tuple[bool, bool, bool]


@dataclass(frozen=True)
class Line:
    """전광판에 표시되는 경기 상태."""
    balls: int = 0
    strikes: int = 0
    outs: int = 0
    bases: Bases = (False, False, False)
    score: int = 0
    homers: int = 0


@dataclass(frozen=True)
class Entry:
    name: str
    runs: int
    homers: int


def level_for(score: int) -> int:
    return 1 + sum(score >= t for t in cfg.LEVEL_THRESHOLDS)


def flight_ms(kmh: float) -> float:
    return cfg.MOUND_METERS / (kmh / 3.6) * 1000 * cfg.TIME_SCALE


def pick_pitch(level: int, rng: Rng) -> cfg.PitchType:
    pool = [p for p in cfg.PITCHES if p.weights[level - 1] > 0]
    roll = rng() * sum(p.weights[level - 1] for p in pool)
    for pitch in pool:
        roll -= pitch.weights[level - 1]
        if roll < 0:
            return pitch
    return pool[-1]


def pick_location(in_zone: bool, rng: Rng) -> tuple[float, float]:
    """존 기준 좌표를 고른다. -1~1 이 스트라이크존 안쪽이다."""
    def span(limit: float) -> float:
        return (rng() * 2 - 1) * limit

    if in_zone:
        return span(0.85), span(0.85)
    off = (-1 if rng() < 0.5 else 1) * (1.25 + rng() * 0.45)
    along = span(1.2)
    return (off, along) if rng() < 0.5 else (along, off)


def classify_swing(err_ms: float, in_zone: bool, level: int, rng: Rng) -> str:
    """err_ms: 방망이 도착 시각 - 공 도착 시각 (음수면 빠른 스윙)."""
    scale = cfg.LEVEL_WINDOW_SCALE[level - 1] * (1 if in_zone else cfg.BALL_ZONE_WINDOW_SCALE)
    miss = abs(err_ms)

    kind = "whiff"
    for name in ("homer", "double", "single", "foul"):
        if miss <= cfg.WINDOWS[name] * scale:
            kind = name
            break

    if not in_zone and kind in ("homer", "double"):
        kind = "single"
    if kind in cfg.FIELDED_OUT and rng() < cfg.FIELDED_OUT[kind]:
        kind = "out"
    return kind


def advance_on_hit(bases: Bases, hit_bases: int) -> tuple[Bases, int]:
    after = [False, False, False]
    runs = 0
    for i, occupied in enumerate(bases):
        if not occupied:
            continue
        if i + hit_bases >= 3:
            runs += 1
        else:
            after[i + hit_bases] = True
    if hit_bases >= 4:
        runs += 1
    else:
        after[hit_bases - 1] = True
    return tuple(after), runs


def advance_on_walk(bases: Bases) -> tuple[Bases, int]:
    """볼넷은 밀려나는 주자만 진루한다."""
    if all(bases):
        return bases, 1
    after = list(bases)
    after[after.index(False)] = True
    return tuple(after), 0


HITS = {"single": (1, "안타!"), "double": (2, "2루타!"), "homer": (4, "홈런!")}


def apply_outcome(line: Line, kind: str) -> tuple[Line, str, bool]:
    """(다음 상태, 전광판 문구, 새 타자 여부)를 돌려준다. 삼진과 아웃은 주자를 건드리지 않는다."""
    if kind == "ball":
        if line.balls + 1 < 4:
            return replace(line, balls=line.balls + 1), "볼", False
        bases, runs = advance_on_walk(line.bases)
        after = replace(line, balls=0, strikes=0, bases=bases, score=line.score + runs)
        return after, "밀어내기!" if runs else "볼넷", True

    if kind in ("called", "whiff"):
        if line.strikes + 1 < 3:
            text = "스트라이크" if kind == "called" else "헛스윙"
            return replace(line, strikes=line.strikes + 1), text, False
        return replace(line, balls=0, strikes=0, outs=line.outs + 1), "삼진!", True

    if kind == "foul":
        return replace(line, strikes=min(2, line.strikes + 1)), "파울", False

    if kind == "out":
        return replace(line, balls=0, strikes=0, outs=line.outs + 1), "아웃", True

    if kind in HITS:
        hit_bases, text = HITS[kind]
        bases, runs = advance_on_hit(line.bases, hit_bases)
        after = replace(
            line, balls=0, strikes=0, bases=bases, score=line.score + runs,
            homers=line.homers + (kind == "homer"),
        )
        return after, text, True

    raise ValueError(f"알 수 없는 판정: {kind}")


def rank_entries(entries: list[Entry]) -> list[tuple[int, Entry]]:
    """득점 > 홈런 순으로 정렬한다. 둘 다 같으면 같은 순위다."""
    ordered = sorted(entries, key=lambda e: (-e.runs, -e.homers))
    ranked: list[tuple[int, Entry]] = []
    for i, entry in enumerate(ordered):
        same = i > 0 and (ordered[i - 1].runs, ordered[i - 1].homers) == (entry.runs, entry.homers)
        ranked.append((ranked[-1][0] if same else i + 1, entry))
    return ranked


def merge_best(entries: list[Entry], entry: Entry) -> list[Entry]:
    """닉네임별 오늘 최고 기록만 남긴다."""
    old = next((e for e in entries if e.name == entry.name), None)
    if old is None:
        return [*entries, entry]
    if (entry.runs, entry.homers) > (old.runs, old.homers):
        return [entry if e is old else e for e in entries]
    return entries
