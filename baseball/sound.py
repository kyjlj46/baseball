"""효과음. 파일 없이 코드로 합성한다. 오디오 장치가 없으면 조용히 아무것도 하지 않는다."""
import array
import math
import random

import pygame


def _lowpass(samples, alpha):
    out = []
    y = 0.0
    for s in samples:
        y += alpha * (s - y)
        out.append(y)
    return out


class Sounds:
    def __init__(self):
        self.bank = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 256)
            self.rate, _, self.channels = pygame.mixer.get_init()
            pygame.mixer.set_num_channels(16)
            self.build()
        except (pygame.error, TypeError, ValueError):
            self.bank = {}

    def make(self, samples, volume=1.0):
        peak = max(1e-6, max(abs(s) for s in samples))
        gain = 32000 * volume / peak
        data = array.array("h")
        for s in samples:
            v = int(s * gain)
            data.extend([v] * self.channels)
        return pygame.mixer.Sound(buffer=data.tobytes())

    def build(self):
        rate = self.rate
        rnd = random.Random(7)

        def seconds(sec):
            return [i / rate for i in range(int(sec * rate))]

        def crack(power):
            # 날카로운 '딱' (고음 클릭 + 노이즈) 과 묵직한 저음 '쿵'
            noise = _lowpass([rnd.uniform(-1, 1) for _ in seconds(0.25)], 0.6)
            return [
                noise[i] * math.exp(-t * 55) * 0.9
                + math.sin(2 * math.pi * 2300 * t) * math.exp(-t * 70) * 0.6
                + math.sin(2 * math.pi * 900 * t) * math.exp(-t * 35) * 0.4
                + math.sin(2 * math.pi * 95 * t) * math.exp(-t * 18) * power
                for i, t in enumerate(seconds(0.25))
            ]

        self.bank["crack_small"] = self.make(crack(0.3), 0.6)
        self.bank["crack"] = self.make(crack(0.7), 0.85)
        self.bank["crack_big"] = self.make(crack(1.3), 1.0)

        # 스윙 바람 소리
        ts = seconds(0.22)
        noise = [rnd.uniform(-1, 1) for _ in ts]
        whoosh = _lowpass(noise, 0.12)
        self.bank["swing"] = self.make(
            [s * math.sin(math.pi * t / 0.22) ** 2 for s, t in zip(whoosh, ts)], 0.35
        )

        # 포수 미트 '퍽'
        ts = seconds(0.15)
        pop = _lowpass([rnd.uniform(-1, 1) for _ in ts], 0.35)
        self.bank["mitt"] = self.make(
            [p * math.exp(-t * 70) + math.sin(2 * math.pi * 160 * t) * math.exp(-t * 30) * 0.8
             for p, t in zip(pop, ts)],
            0.7,
        )

        # 홈런 함성
        ts = seconds(2.2)
        roar = _lowpass(_lowpass([rnd.uniform(-1, 1) for _ in ts], 0.25), 0.4)
        self.bank["cheer"] = self.make(
            [r * min(1.0, t / 0.25) * math.exp(-max(0.0, t - 0.6) * 1.6)
             * (0.8 + 0.2 * math.sin(t * 23)) for r, t in zip(roar, ts)],
            0.55,
        )

    def play(self, name):
        sound = self.bank.get(name)
        if sound:
            sound.play()

    def outcome(self, kind):
        if kind == "homer":
            self.play("crack_big")
            self.play("cheer")
        elif kind in ("double", "out"):
            self.play("crack")
        elif kind in ("single", "foul"):
            self.play("crack_small" if kind == "foul" else "crack")
        else:
            self.play("mitt")
