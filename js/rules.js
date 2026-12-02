// 화면과 무관한 순수 규칙. tests/test.html 에서 그대로 검증한다.
(function () {
  const cfg = BB.config;

  function levelFor(score) {
    return 1 + cfg.levelThresholds.filter((t) => score >= t).length;
  }

  function flightMs(kmh) {
    return (cfg.moundMeters / (kmh / 3.6)) * 1000 * cfg.timeScale;
  }

  function pickPitch(level, rng) {
    const pool = cfg.pitches.filter((p) => p.weights[level - 1] > 0);
    const total = pool.reduce((sum, p) => sum + p.weights[level - 1], 0);
    let roll = rng() * total;
    for (const p of pool) {
      roll -= p.weights[level - 1];
      if (roll < 0) return p;
    }
    return pool[pool.length - 1];
  }

  // 존 기준 좌표: -1~1 이 스트라이크존 안쪽이다.
  function pickLocation(inZone, rng) {
    const span = (max) => (rng() * 2 - 1) * max;
    if (inZone) return { nx: span(0.85), ny: span(0.85) };
    const off = (rng() < 0.5 ? -1 : 1) * (1.25 + rng() * 0.45);
    const along = span(1.2);
    return rng() < 0.5 ? { nx: off, ny: along } : { nx: along, ny: off };
  }

  // errMs: 방망이 도착 시각 - 공 도착 시각 (음수면 빠른 스윙)
  function classifySwing(errMs, inZone, level, rng) {
    const w = cfg.windows;
    const scale = cfg.levelWindowScale[level - 1] * (inZone ? 1 : cfg.ballZoneWindowScale);
    const miss = Math.abs(errMs);

    let kind = 'whiff';
    if (miss <= w.homer * scale) kind = 'homer';
    else if (miss <= w.double * scale) kind = 'double';
    else if (miss <= w.single * scale) kind = 'single';
    else if (miss <= w.foul * scale) kind = 'foul';

    if (!inZone && (kind === 'homer' || kind === 'double')) kind = 'single';
    if ((kind === 'single' || kind === 'double') && rng() < cfg.fieldedOut[kind]) kind = 'out';
    return kind;
  }

  function advanceOnHit(bases, hitBases) {
    const next = [false, false, false];
    let runs = 0;
    for (let i = 2; i >= 0; i--) {
      if (!bases[i]) continue;
      const to = i + hitBases;
      if (to >= 3) runs++;
      else next[to] = true;
    }
    if (hitBases >= 4) runs++;
    else next[hitBases - 1] = true;
    return { bases: next, runs };
  }

  // 볼넷은 밀려나는 주자만 진루한다.
  function advanceOnWalk(bases) {
    const emptyBase = bases.indexOf(false);
    if (emptyBase === -1) return { bases: [true, true, true], runs: 1 };
    const next = bases.slice();
    next[emptyBase] = true;
    return { bases: next, runs: 0 };
  }

  const HITS = {
    single: { bases: 1, text: '안타!' },
    double: { bases: 2, text: '2루타!' },
    homer: { bases: 4, text: '홈런!' },
  };

  // 카운트/주자/점수의 다음 상태를 돌려준다. 삼진과 아웃은 주자를 건드리지 않는다.
  function applyOutcome(s, kind) {
    const next = {
      balls: s.balls, strikes: s.strikes, outs: s.outs,
      bases: s.bases.slice(), score: s.score, homers: s.homers,
      newBatter: false, text: '',
    };
    const batterDone = () => { next.balls = 0; next.strikes = 0; next.newBatter = true; };
    const strikeOut = () => { next.outs++; batterDone(); next.text = '삼진!'; };

    if (kind === 'ball') {
      next.balls++;
      next.text = '볼';
      if (next.balls === 4) {
        const walk = advanceOnWalk(next.bases);
        next.bases = walk.bases;
        next.score += walk.runs;
        batterDone();
        next.text = walk.runs ? '밀어내기!' : '볼넷';
      }
    } else if (kind === 'called' || kind === 'whiff') {
      next.strikes++;
      next.text = kind === 'called' ? '스트라이크' : '헛스윙';
      if (next.strikes === 3) strikeOut();
    } else if (kind === 'foul') {
      if (next.strikes < 2) next.strikes++;
      next.text = '파울';
    } else if (kind === 'out') {
      next.outs++;
      batterDone();
      next.text = '아웃';
    } else if (HITS[kind]) {
      const hit = advanceOnHit(next.bases, HITS[kind].bases);
      next.bases = hit.bases;
      next.score += hit.runs;
      if (kind === 'homer') next.homers++;
      batterDone();
      next.text = HITS[kind].text;
    } else {
      throw new Error('알 수 없는 판정: ' + kind);
    }
    return next;
  }

  // 득점 > 홈런 순으로 정렬. 둘 다 같으면 같은 순위다.
  function rankEntries(entries) {
    const sorted = entries.slice().sort((a, b) => b.runs - a.runs || b.homers - a.homers);
    let rank = 0;
    return sorted.map((e, i) => {
      const prev = sorted[i - 1];
      if (!prev || prev.runs !== e.runs || prev.homers !== e.homers) rank = i + 1;
      return { ...e, rank };
    });
  }

  // 닉네임별 오늘 최고 기록만 남긴다.
  function mergeBest(entries, entry) {
    const old = entries.find((e) => e.name === entry.name);
    if (!old) return entries.concat(entry);
    const better = entry.runs > old.runs || (entry.runs === old.runs && entry.homers > old.homers);
    return better ? entries.map((e) => (e === old ? entry : e)) : entries;
  }

  BB.rules = {
    levelFor, flightMs, pickPitch, pickLocation, classifySwing,
    advanceOnHit, advanceOnWalk, applyOutcome, rankEntries, mergeBest,
  };
})();
