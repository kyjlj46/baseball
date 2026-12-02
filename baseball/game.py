"""경기 진행 상태 머신: idle -> ready -> windup -> flight -> result -> ... -> over"""
import random
from dataclasses import dataclass
from typing import Callable, Optional

from baseball import config as cfg
from baseball import rules
from baseball.rules import Line


@dataclass
class Pitch:
    type: cfg.PitchType
    in_zone: bool
    nx: float
    ny: float
    break_sign: int
    fly_dir: int
    start_at: float
    flight_ms: float
    swing_contact_at: Optional[float] = None
    swing_kind: Optional[str] = None
    contact_progress: Optional[float] = None

    @property
    def arrive_at(self) -> float:
        return self.start_at + self.flight_ms


@dataclass(frozen=True)
class Mark:
    nx: float
    ny: float
    strike: bool
    n: int


@dataclass(frozen=True)
class Outcome:
    kind: str
    text: str
    new_batter: bool


class Game:
    def __init__(
        self,
        side: str = "right",
        rng: Callable[[], float] = random.random,
        on_outcome: Optional[Callable[[str], None]] = None,
    ):
        self.side = side
        self.rng = rng
        self.on_outcome = on_outcome

        self.clock = 0.0
        self.phase = "idle"
        self.phase_at = 0.0

        self.line = Line()
        self.level = 1
        self.pitch: Optional[Pitch] = None
        self.marks: list[Mark] = []  # 현재 타자가 상대한 공의 도착 위치
        self.swing_at = float("-inf")
        self.outcome: Optional[Outcome] = None
        self.pitches_thrown = 0

    def start(self) -> None:
        self.enter("ready")

    def enter(self, phase: str) -> None:
        self.phase = phase
        self.phase_at = self.clock

    @property
    def phase_elapsed(self) -> float:
        return self.clock - self.phase_at

    def update(self, dt_ms: float) -> None:
        # 창을 옮기는 동안 루프가 멈춰도 공이 순간이동하지 않도록 한 번의 진행을 제한한다.
        self.clock += min(dt_ms, 50)

        if self.phase == "ready" and self.phase_elapsed >= cfg.READY_MS:
            self.throw_pitch()
        elif self.phase == "windup" and self.clock >= self.pitch.start_at:
            self.enter("flight")
        elif self.phase == "flight":
            self.update_flight()
        elif self.phase == "result" and self.phase_elapsed >= cfg.RESULT_MS:
            self.finish_result()

    def throw_pitch(self) -> None:
        pitch_type = rules.pick_pitch(self.level, self.rng)
        in_zone = self.rng() < pitch_type.strike
        nx, ny = rules.pick_location(in_zone, self.rng)
        self.pitch = Pitch(
            type=pitch_type,
            in_zone=in_zone,
            nx=nx,
            ny=ny,
            break_sign=-1 if self.rng() < 0.5 else 1,
            fly_dir=-1 if self.rng() < 0.5 else 1,
            start_at=self.clock + cfg.WINDUP_MS,
            flight_ms=rules.flight_ms(pitch_type.kmh),
        )
        self.outcome = None
        self.pitches_thrown += 1
        self.enter("windup")

    def pitch_progress(self) -> float:
        """공의 진행도(0~1). 어떤 구종이든 arrive_at 에 정확히 1 이 된다."""
        p = self.pitch
        u = min(1.0, max(0.0, (self.clock - p.start_at) / p.flight_ms))
        if p.type.profile == "accel":
            return u ** 2.2
        if p.type.profile == "decel":
            return 1 - (1 - u) ** 2
        return u

    def swing(self, offset_ms: float = 0) -> None:
        at = self.clock + max(-50, min(50, offset_ms))
        if self.phase == "ready":
            self.swing_at = at  # 투구 전 헛손질은 모션만 보여주고 판정하지 않는다.
            return
        if self.phase not in ("windup", "flight") or self.pitch.swing_kind is not None:
            return

        self.swing_at = at
        p = self.pitch
        p.swing_contact_at = at + cfg.SWING_CONTACT_MS
        p.swing_kind = rules.classify_swing(p.swing_contact_at - p.arrive_at, p.in_zone, self.level, self.rng)

    def update_flight(self) -> None:
        p = self.pitch
        if p.swing_kind is not None:
            if self.clock >= p.swing_contact_at and (p.swing_kind != "whiff" or self.clock >= p.arrive_at):
                self.resolve(p.swing_kind)
            return
        # 이 시각이 지나면 스윙해도 맞힐 수 없으므로 지켜본 공으로 처리한다.
        scale = cfg.LEVEL_WINDOW_SCALE[self.level - 1]
        last_chance = max(0, cfg.WINDOWS["foul"] * scale - cfg.SWING_CONTACT_MS)
        if self.clock >= p.arrive_at + last_chance:
            self.resolve("called" if p.in_zone else "ball")

    def resolve(self, kind: str) -> None:
        p = self.pitch
        p.contact_progress = self.pitch_progress()
        self.marks.append(Mark(p.nx, p.ny, p.in_zone, len(self.marks) + 1))

        self.line, text, new_batter = rules.apply_outcome(self.line, kind)
        self.outcome = Outcome(kind, text, new_batter)
        self.enter("result")
        if self.on_outcome:
            self.on_outcome(kind)

    def finish_result(self) -> None:
        if self.line.outs >= cfg.MAX_OUTS:
            self.enter("over")
            return
        if self.outcome.new_batter:
            self.marks = []
        self.level = rules.level_for(self.line.score)
        self.pitch = None
        self.enter("ready")
