// 경기 진행 상태 머신: idle -> ready -> windup -> flight -> result -> ... -> over
(function () {
  const cfg = BB.config;
  const rules = BB.rules;

  class Game {
    constructor({ side = 'right', rng = Math.random, onOutcome = null } = {}) {
      this.side = side;
      this.rng = rng;
      this.onOutcome = onOutcome;

      this.clock = 0;
      this.phase = 'idle';
      this.phaseAt = 0;

      this.score = 0;
      this.homers = 0;
      this.outs = 0;
      this.balls = 0;
      this.strikes = 0;
      this.bases = [false, false, false];
      this.level = 1;

      this.pitch = null;
      this.marks = []; // 현재 타자가 상대한 공의 도착 위치
      this.swingAt = -Infinity;
      this.outcome = null;
      this.pitchesThrown = 0;
    }

    start() {
      this.enter('ready');
    }

    enter(phase) {
      this.phase = phase;
      this.phaseAt = this.clock;
    }

    get phaseElapsed() {
      return this.clock - this.phaseAt;
    }

    // 탭이 가려져 프레임이 끊기면 시간도 멈추도록 한 프레임을 50ms로 제한한다.
    update(dtMs) {
      this.clock += Math.min(dtMs, 50);

      if (this.phase === 'ready' && this.phaseElapsed >= cfg.readyMs) {
        this.throwPitch();
      } else if (this.phase === 'windup' && this.clock >= this.pitch.startAt) {
        this.enter('flight');
      } else if (this.phase === 'flight') {
        this.updateFlight();
      } else if (this.phase === 'result' && this.phaseElapsed >= cfg.resultMs) {
        this.finishResult();
      }
    }

    throwPitch() {
      const def = rules.pickPitch(this.level, this.rng);
      const inZone = this.rng() < def.strike;
      const startAt = this.clock + cfg.windupMs;
      const flight = rules.flightMs(def.kmh);
      this.pitch = {
        def,
        inZone,
        ...rules.pickLocation(inZone, this.rng),
        breakSign: this.rng() < 0.5 ? -1 : 1,
        startAt,
        flightMs: flight,
        arriveAt: startAt + flight,
        swing: null,
        contactProgress: null,
        flyDir: this.rng() < 0.5 ? -1 : 1,
      };
      this.outcome = null;
      this.pitchesThrown++;
      this.enter('windup');
    }

    // 공의 진행도(0~1). 어떤 구종이든 arriveAt 에 정확히 1 이 된다.
    pitchProgress() {
      const p = this.pitch;
      const u = Math.min(1, Math.max(0, (this.clock - p.startAt) / p.flightMs));
      if (p.def.profile === 'accel') return Math.pow(u, 2.2);
      if (p.def.profile === 'decel') return 1 - Math.pow(1 - u, 2);
      return u;
    }

    // 키 입력은 프레임 사이에 들어오므로 offsetMs 로 실제 입력 시각을 보정한다.
    swing(offsetMs = 0) {
      const at = this.clock + Math.max(-50, Math.min(50, offsetMs));
      if (this.phase === 'ready') {
        this.swingAt = at; // 투구 전 헛손질은 모션만 보여주고 판정하지 않는다.
        return;
      }
      if (this.phase !== 'windup' && this.phase !== 'flight') return;
      if (this.pitch.swing) return;

      this.swingAt = at;
      const contactAt = at + cfg.swingContactMs;
      const kind = rules.classifySwing(contactAt - this.pitch.arriveAt, this.pitch.inZone, this.level, this.rng);
      this.pitch.swing = { contactAt, kind };
    }

    updateFlight() {
      const p = this.pitch;
      if (p.swing) {
        if (this.clock < p.swing.contactAt) return;
        if (p.swing.kind !== 'whiff' || this.clock >= p.arriveAt) this.resolve(p.swing.kind);
        return;
      }
      // 이 시각이 지나면 스윙해도 맞힐 수 없으므로 지켜본 공으로 처리한다.
      const scale = cfg.levelWindowScale[this.level - 1];
      const lastChance = Math.max(0, cfg.windows.foul * scale - cfg.swingContactMs);
      if (this.clock >= p.arriveAt + lastChance) this.resolve(p.inZone ? 'called' : 'ball');
    }

    resolve(kind) {
      const p = this.pitch;
      p.contactProgress = this.pitchProgress();
      this.marks.push({ nx: p.nx, ny: p.ny, strike: p.inZone, n: this.marks.length + 1 });

      const next = rules.applyOutcome(this, kind);
      this.balls = next.balls;
      this.strikes = next.strikes;
      this.outs = next.outs;
      this.bases = next.bases;
      this.score = next.score;
      this.homers = next.homers;

      this.outcome = { kind, text: next.text, newBatter: next.newBatter };
      this.enter('result');
      if (this.onOutcome) this.onOutcome(kind);
    }

    finishResult() {
      if (this.outs >= cfg.maxOuts) {
        this.enter('over');
        return;
      }
      if (this.outcome.newBatter) this.marks = [];
      this.level = rules.levelFor(this.score);
      this.pitch = null;
      this.enter('ready');
    }
  }

  BB.Game = Game;
})();
