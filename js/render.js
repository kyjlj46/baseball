// Canvas 그리기. 게임 상태를 읽기만 하고 바꾸지 않는다. 좌표는 540x900 논리 픽셀.
(function () {
  const cfg = BB.config;

  const W = 540;
  const H = 900;
  const HORIZON = 240;
  const VP = { x: 270, y: 300 }; // 소실점
  const ZONE = { x: 270, y: 640, hw: 75, hh: 90 };
  const RELEASE = { x: 286, y: 268 }; // 투수 손 위치
  const F0 = 0.1; // 릴리스 지점의 원근 배율
  const BALL_R = 13;

  const C = {
    sky: '#101c2e', stands: '#1c2b3d', fence: '#16402f', grass: '#2f7a48', grassDark: '#2a6e41',
    dirt: '#a9794c', line: '#f2f5ef', board: '#0d1411', boardLine: '#31463a',
    text: '#f2f5ef', muted: '#a9b8ae', amber: '#ffc83d', red: '#ff5a4f', green: '#5ee08a', off: '#2a3a31',
    jersey: '#e9edf2', jerseyLine: '#2b4f9e', pants: '#d6dbe2', skin: '#e0b48c', helmet: '#1f3b7a', bat: '#c98d4d',
  };

  const FONT = '"Malgun Gothic", "Apple SD Gothic Neo", "Noto Sans KR", system-ui, sans-serif';
  const reduceMotion = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

  function ballAt(pitch, progress) {
    const p = progress;
    const f = 1 / (1 + (1 - p) * (1 / F0 - 1));
    const def = pitch.def;
    const rx = (RELEASE.x - VP.x) / F0;
    const ry = (RELEASE.y - VP.y) / F0;
    const tx = ZONE.x + pitch.nx * ZONE.hw - VP.x;
    const ty = ZONE.y + pitch.ny * ZONE.hh - VP.y;

    // 변화량은 (1-p)에 비례해 도착 시점에 0이 되므로 공은 항상 표시된 위치에 꽂힌다.
    let wx = rx + (tx - rx) * p + (def.breakX || 0) * pitch.breakSign * (1 - p);
    let wy = ry + (ty - ry) * p + (def.breakY || 0) * (1 - p);
    if (def.wobble) {
      wx += Math.sin(p * 21) * def.wobble * (1 - p);
      wy += Math.cos(p * 17) * def.wobble * (1 - p);
    }
    if (def.zigzag) wx += Math.sin(p * Math.PI * 5) * def.zigzag * (1 - p);

    return { x: VP.x + wx * f, y: VP.y + wy * f, r: Math.max(2, BALL_R * f) };
  }

  function text(ctx, str, x, y, size, color, align = 'center', weight = '700') {
    ctx.font = `${weight} ${size}px ${FONT}`;
    ctx.fillStyle = color;
    ctx.textAlign = align;
    ctx.textBaseline = 'middle';
    ctx.fillText(str, x, y);
  }

  function roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }

  function limb(ctx, x1, y1, x2, y2, width, color) {
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
  }

  function circle(ctx, x, y, r, color) {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  }

  function drawField(ctx) {
    ctx.fillStyle = C.sky;
    ctx.fillRect(0, 0, W, HORIZON);
    ctx.fillStyle = C.stands;
    ctx.fillRect(0, 170, W, HORIZON - 170 - 22);
    for (let x = 6; x < W; x += 14) {
      for (let y = 178; y < HORIZON - 26; y += 9) {
        circle(ctx, x + (y % 2) * 5, y, 2, (x * 7 + y * 13) % 5 === 0 ? '#5d6f85' : '#34465b');
      }
    }
    ctx.fillStyle = C.fence;
    ctx.fillRect(0, HORIZON - 22, W, 22);

    ctx.fillStyle = C.grass;
    ctx.fillRect(0, HORIZON, W, H - HORIZON);
    ctx.fillStyle = C.grassDark;
    for (let i = 0; i < 5; i += 2) {
      const y0 = HORIZON + i * i * 22;
      const y1 = HORIZON + (i + 1) * (i + 1) * 22;
      ctx.fillRect(0, y0, W, y1 - y0);
    }

    // 내야 흙과 파울 라인
    ctx.fillStyle = C.dirt;
    ctx.beginPath();
    ctx.moveTo(270, 262);
    ctx.lineTo(W + 150, 800);
    ctx.lineTo(W + 150, H);
    ctx.lineTo(-150, H);
    ctx.lineTo(-150, 800);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = C.grass;
    ctx.beginPath();
    ctx.moveTo(270, 300);
    ctx.lineTo(430, 480);
    ctx.lineTo(270, 650);
    ctx.lineTo(110, 480);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = C.dirt;
    ctx.beginPath();
    ctx.ellipse(270, 332, 42, 11, 0, 0, Math.PI * 2);
    ctx.fill();

    limb(ctx, 270, 800, -80, 430, 4, C.line);
    limb(ctx, 270, 800, 620, 430, 4, C.line);

    // 홈플레이트
    ctx.fillStyle = C.line;
    ctx.beginPath();
    ctx.moveTo(222, 782);
    ctx.lineTo(318, 782);
    ctx.lineTo(318, 800);
    ctx.lineTo(270, 824);
    ctx.lineTo(222, 800);
    ctx.closePath();
    ctx.fill();
  }

  function drawPitcher(ctx, game) {
    const x = 270;
    const y = 330;
    let t = 0;
    if (game.phase === 'windup') t = Math.min(1, game.phaseElapsed / cfg.windupMs);
    else if (game.phase === 'flight' || game.phase === 'result') t = 1;

    const lift = Math.sin(Math.min(1, t * 1.4) * Math.PI) * 16;
    limb(ctx, x - 6, y - 26, x - 8, y, 6, C.pants);
    limb(ctx, x + 6, y - 26, x + 9, y - lift, 6, C.pants);
    limb(ctx, x, y - 52, x, y - 26, 15, C.jersey);

    // 팔은 뒤로 젖혔다가 릴리스 지점에서 앞으로 나온다.
    const angle = t < 0.8 ? -0.3 - (t / 0.8) * 2.6 : -2.9 + ((t - 0.8) / 0.2) * 1.9;
    const hx = x + 8 + Math.cos(angle) * 22;
    const hy = y - 50 + Math.sin(angle) * 22;
    limb(ctx, x + 8, y - 50, hx, hy, 5, C.jersey);
    limb(ctx, x - 8, y - 50, x - 15, y - 34, 5, C.jersey);
    circle(ctx, x, y - 64, 8, C.skin);
    ctx.fillStyle = C.helmet;
    ctx.beginPath();
    ctx.arc(x, y - 66, 8, Math.PI, 0);
    ctx.fill();
    if (t < 0.85) circle(ctx, hx, hy, 3, '#ffffff');
  }

  function drawZone(ctx, game) {
    const l = ZONE.x - ZONE.hw;
    const t = ZONE.y - ZONE.hh;
    ctx.strokeStyle = 'rgba(255,255,255,0.85)';
    ctx.lineWidth = 2;
    ctx.strokeRect(l, t, ZONE.hw * 2, ZONE.hh * 2);
    ctx.strokeStyle = 'rgba(255,255,255,0.22)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let i = 1; i < 3; i++) {
      ctx.moveTo(l + (ZONE.hw * 2 * i) / 3, t);
      ctx.lineTo(l + (ZONE.hw * 2 * i) / 3, t + ZONE.hh * 2);
      ctx.moveTo(l, t + (ZONE.hh * 2 * i) / 3);
      ctx.lineTo(l + ZONE.hw * 2, t + (ZONE.hh * 2 * i) / 3);
    }
    ctx.stroke();

    // 스트라이크는 채운 원, 볼은 빈 원으로 표시한다.
    for (const m of game.marks) {
      const x = ZONE.x + m.nx * ZONE.hw;
      const y = ZONE.y + m.ny * ZONE.hh;
      ctx.beginPath();
      ctx.arc(x, y, BALL_R, 0, Math.PI * 2);
      if (m.strike) {
        ctx.fillStyle = C.red;
        ctx.fill();
      } else {
        ctx.fillStyle = 'rgba(0,0,0,0.45)';
        ctx.fill();
        ctx.strokeStyle = C.green;
        ctx.lineWidth = 3;
        ctx.stroke();
      }
      text(ctx, String(m.n), x, y + 1, 14, m.strike ? '#ffffff' : C.green);
    }
  }

  function batAngle(t) {
    const hit = cfg.swingContactMs / cfg.swingTotalMs;
    if (t <= 0) return -2.25;
    if (t < hit) return -2.25 + (t / hit) * 2.25;
    if (t < 1) return ((t - hit) / (1 - hit)) * 1.1;
    return 1.1;
  }

  function drawBatter(ctx, game) {
    const elapsed = game.clock - game.swingAt;
    const t = Math.min(1.5, Math.max(0, elapsed / cfg.swingTotalMs));
    const swinging = t > 0 && t < 1.5;

    ctx.save();
    // 포수 시점에서 우타자는 화면 왼쪽, 좌타자는 화면 오른쪽에 선다.
    if (game.side === 'left') {
      ctx.translate(W, 0);
      ctx.scale(-1, 1);
    }

    const twist = swinging ? Math.min(1, t * 2) * 14 : 0;
    const hipX = 112 + twist * 0.4;
    const hipY = 690;
    const shoulderX = 118 + twist;
    const shoulderY = 575;
    const handX = 164 + twist;
    const handY = swinging ? 610 : 590;

    limb(ctx, hipX - 14, hipY, 78, 815, 24, C.pants);
    limb(ctx, hipX + 14, hipY, 158 + twist * 0.5, 815, 24, C.pants);
    limb(ctx, 78, 815, 66, 822, 18, '#20242a');
    limb(ctx, 158 + twist * 0.5, 815, 170 + twist * 0.5, 822, 18, '#20242a');

    limb(ctx, shoulderX, shoulderY + 10, hipX, hipY - 8, 58, C.jersey);
    limb(ctx, shoulderX, shoulderY - 16, hipX, hipY - 10, 5, C.jerseyLine);

    limb(ctx, shoulderX - 26, shoulderY, handX, handY, 16, C.jersey);
    limb(ctx, shoulderX + 24, shoulderY, handX, handY + 4, 16, C.jersey);

    // 방망이
    const angle = swinging ? batAngle(t) : -2.25;
    const len = t >= cfg.swingContactMs / cfg.swingTotalMs && swinging ? 170 - (t - 0.27) * 60 : 170;
    ctx.save();
    ctx.translate(handX, handY);
    ctx.rotate(angle);
    limb(ctx, 0, 0, len * 0.5, 0, 8, C.bat);
    limb(ctx, len * 0.5, 0, len, 0, 14, C.bat);
    ctx.restore();
    circle(ctx, handX, handY, 11, C.skin);

    circle(ctx, shoulderX + 4, 530, 30, C.skin);
    ctx.fillStyle = C.helmet;
    ctx.beginPath();
    ctx.arc(shoulderX + 4, 526, 32, Math.PI * 0.95, Math.PI * 2.1);
    ctx.fill();
    ctx.restore();
  }

  function drawBallSprite(ctx, x, y, r, alpha = 1) {
    ctx.save();
    ctx.globalAlpha = alpha;
    circle(ctx, x, y, r, '#ffffff');
    if (r > 5) {
      ctx.strokeStyle = C.red;
      ctx.lineWidth = Math.max(1, r * 0.12);
      ctx.beginPath();
      ctx.arc(x - r * 1.05, y, r * 0.8, -0.8, 0.8);
      ctx.moveTo(x + r * 1.05 + r * 0.8 * Math.cos(Math.PI + 0.8), y + r * 0.8 * Math.sin(Math.PI + 0.8));
      ctx.arc(x + r * 1.05, y, r * 0.8, Math.PI + 0.8, Math.PI - 0.8, true);
      ctx.stroke();
    }
    ctx.restore();
  }

  const FLY_TARGET = {
    single: { dx: 150, y: 270, arc: 70 },
    double: { dx: 245, y: 235, arc: 110 },
    homer: { dx: 90, y: 110, arc: 150 },
    out: { dx: 70, y: 285, arc: 140 },
    foul: { dx: 330, y: 480, arc: 180 },
  };

  function drawBall(ctx, game) {
    const pitch = game.pitch;
    if (!pitch) return;

    if (game.phase === 'flight') {
      const u = (game.clock - pitch.startAt) / pitch.flightMs;
      const hidden = pitch.def.ghost && u > 0.25 && u < 0.85;
      if (hidden) return;
      const b = ballAt(pitch, game.pitchProgress());
      drawBallSprite(ctx, b.x, b.y, b.r);
      return;
    }

    if (game.phase !== 'result' || !game.outcome) return;
    const fly = FLY_TARGET[game.outcome.kind];
    if (!fly) {
      // 치지 못한 공은 도착 위치에 멈추고 테두리를 표시한다.
      const b = ballAt(pitch, 1);
      ctx.strokeStyle = C.amber;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.arc(b.x, b.y, b.r + 5, 0, Math.PI * 2);
      ctx.stroke();
      return;
    }
    const from = ballAt(pitch, pitch.contactProgress);
    const t = Math.min(1, game.phaseElapsed / 900);
    const ease = 1 - Math.pow(1 - t, 2);
    const x = from.x + (ZONE.x + fly.dx * pitch.flyDir - from.x) * ease;
    const y = from.y + (fly.y - from.y) * ease - Math.sin(t * Math.PI) * fly.arc;
    drawBallSprite(ctx, x, y, Math.max(2.5, from.r * (1 - ease * 0.8)));
  }

  function dots(ctx, label, x, y, filled, total, color) {
    text(ctx, label, x, y, 16, C.muted);
    for (let i = 0; i < total; i++) {
      circle(ctx, x + 24 + i * 22, y, 8, i < filled ? color : C.off);
    }
  }

  function drawBases(ctx, game) {
    const cx = 148;
    const cy = 95;
    const pos = [[cx + 24, cy], [cx, cy - 24], [cx - 24, cy]];
    pos.forEach(([x, y], i) => {
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(Math.PI / 4);
      ctx.fillStyle = game.bases[i] ? C.amber : C.off;
      ctx.fillRect(-10, -10, 20, 20);
      ctx.restore();
    });
  }

  function drawBoard(ctx, game) {
    ctx.fillStyle = C.board;
    roundRect(ctx, 10, 10, W - 20, 150, 10);
    ctx.fill();
    ctx.strokeStyle = C.boardLine;
    ctx.lineWidth = 2;
    ctx.stroke();

    text(ctx, '득점', 66, 34, 15, C.muted);
    text(ctx, String(game.score), 66, 78, 52, C.amber);
    text(ctx, `홈런 ${game.homers}`, 66, 130, 16, C.text);
    drawBases(ctx, game);

    let main;
    let mainColor = C.text;
    let sub = '';
    if (game.outcome && game.phase === 'result') {
      main = game.outcome.text;
      const k = game.outcome.kind;
      if (k === 'homer' || k === 'double' || k === 'single') mainColor = C.amber;
      else if (k === 'ball') mainColor = C.green;
      else mainColor = C.red;
      sub = `${game.pitch.def.name} ${game.pitch.def.kmh}km/h`;
    } else if (game.phase === 'over') {
      main = '경기 종료';
    } else {
      main = `${game.strikes} 스트라이크`;
    }
    text(ctx, `LEVEL ${game.level}`, 280, 34, 16, C.muted);
    text(ctx, main, 280, 82, main.length >= 5 ? 28 : 38, mainColor);
    if (sub) text(ctx, sub, 280, 130, 16, C.muted, 'center', '400');

    dots(ctx, 'B', 386, 48, game.balls, 3, C.green);
    dots(ctx, 'S', 386, 85, game.strikes, 2, C.amber);
    dots(ctx, 'O', 386, 122, game.outs, cfg.maxOuts, C.red);
  }

  function shakeAmount(game) {
    if (reduceMotion || game.phase !== 'result' || !game.outcome) return 0;
    const peak = cfg.shake[game.outcome.kind];
    if (!peak) return 0;
    return peak * Math.max(0, 1 - game.phaseElapsed / 450);
  }

  function render(ctx, game) {
    const s = shakeAmount(game);
    ctx.save();
    if (s > 0) ctx.translate((Math.random() - 0.5) * s * 2, (Math.random() - 0.5) * s * 2);

    drawField(ctx);
    drawPitcher(ctx, game);
    drawZone(ctx, game);
    // 공은 거리상 타자보다 멀리 있다가 도착 순간 타자 앞을 지나간다.
    drawBatter(ctx, game);
    drawBall(ctx, game);
    ctx.restore();

    drawBoard(ctx, game);
    if (game.pitchesThrown <= 3 && game.phase !== 'idle' && game.phase !== 'over') {
      text(ctx, '스페이스바 또는 화면 터치로 스윙', W / 2, 870, 16, C.text, 'center', '400');
    }
  }

  BB.render = render;
  BB.render.size = { W, H };
  BB.render.ballAt = ballAt;
  BB.render.ZONE = ZONE;
})();
