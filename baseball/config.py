"""게임 밸런스 수치. 난이도를 바꿀 때는 이 파일만 고치면 된다."""
from dataclasses import dataclass


@dataclass(frozen=True)
class PitchType:
    id: str
    name: str
    kmh: int
    strike: float  # 스트라이크존에 들어올 확률
    weights: tuple[int, int, int, int]  # 레벨 1~4에서 뽑힐 비중
    break_x: int = 0
    break_y: int = 0
    profile: str = "linear"  # linear 등속 / accel 갈수록 가속 / decel 갈수록 감속
    wobble: int = 0
    zigzag: int = 0
    ghost: bool = False


MOUND_METERS = 18.44
TIME_SCALE = 1.7  # 실제 비행시간 대비 배율. 낮출수록 공이 빨라진다.

READY_MS = 700
WINDUP_MS = 750
RESULT_MS = 1400
SWING_CONTACT_MS = 70  # 키를 누른 뒤 방망이가 공 위치에 닿기까지의 시간
SWING_TOTAL_MS = 260

# 타이밍 오차(ms)별 판정. 위에서부터 먼저 맞는 값을 적용한다.
WINDOWS = {"homer": 10, "double": 22, "single": 42, "foul": 80}
LEVEL_WINDOW_SCALE = (1, 0.9, 0.8, 0.7)
BALL_ZONE_WINDOW_SCALE = 0.6  # 볼에 스윙하면 판정 구간이 좁아지고 안타까지만 나온다.
FIELDED_OUT = {"single": 0.3, "double": 0.15}  # 맞혀도 수비에 잡힐 확률

LEVEL_THRESHOLDS = (5, 10, 15)  # 이 득점에 도달하면 레벨 상승 (최대 4)
MAX_OUTS = 3

SHAKE = {"foul": 3, "out": 5, "single": 7, "double": 12, "homer": 22}
# 히트스톱: 맞는 순간 화면을 잠깐 멈춰 손맛을 준다 (ms)
HITSTOP = {"foul": 35, "out": 50, "single": 70, "double": 100, "homer": 170}
HIT_KINDS = ("foul", "out", "single", "double", "homer")

# 선수 정보. assets/ 폴더에 같은 이름의 사진(png/jpg)을 넣으면 얼굴이 사진으로 바뀐다.
BATTER = {"name": "오타니 쇼헤이", "number": 17, "photo": "batter"}
PITCHER = {"name": "박찬호", "number": 61, "photo": "pitcher"}
RUMBLE = {  # 게임패드 진동: (저주파 세기, 고주파 세기, 지속 ms)
    "single": (0.2, 0.4, 60),
    "double": (0.5, 0.7, 140),
    "homer": (1.0, 1.0, 350),
}

PITCHES = (
    PitchType("fastball", "직구", 146, 0.65, (6, 4, 3, 2)),
    PitchType("twoseam", "투심", 140, 0.65, (3, 3, 2, 1), break_x=120),
    PitchType("cutter", "커터", 136, 0.6, (2, 3, 2, 1), break_x=140),
    PitchType("slider", "슬라이더", 128, 0.55, (1, 3, 3, 2), break_x=300),
    PitchType("curve", "커브", 112, 0.55, (1, 3, 3, 2), break_y=-300),
    PitchType("change", "체인지업", 118, 0.55, (1, 3, 3, 2), profile="decel"),
    PitchType("fork", "포크", 128, 0.5, (0, 2, 3, 2), break_y=-200),
    PitchType("knuckle", "너클볼", 105, 0.6, (0, 1, 2, 2), wobble=90),
    PitchType("ghost", "고스트공", 140, 0.7, (0, 0, 2, 3), ghost=True),
    PitchType("accel", "가속 마구", 120, 0.7, (0, 0, 2, 3), profile="accel"),
    PitchType("decel", "감속 마구", 155, 0.7, (0, 0, 2, 3), profile="decel"),
    PitchType("zigzag", "지그재그 마구", 125, 0.7, (0, 0, 1, 3), zigzag=420),
    PitchType("light", "광속구", 400, 0.9, (0, 0, 1, 3)),
)
