// 화면 연결: 입력, 패널, 랭킹 저장, 프레임 루프
(function () {
  const cfg = BB.config;
  const { W, H } = BB.render.size;

  const canvas = document.getElementById('game');
  const ctx = canvas.getContext('2d');
  const titlePanel = document.getElementById('title-panel');
  const overPanel = document.getElementById('over-panel');
  const nicknameInput = document.getElementById('nickname');

  let game = new BB.Game();
  let lastFrame = performance.now();
  let scoreSaved = false;

  // localStorage 는 차단될 수 있으므로 실패해도 게임은 그대로 진행한다.
  const store = {
    get(key, fallback) {
      try {
        const raw = localStorage.getItem(key);
        return raw === null ? fallback : JSON.parse(raw);
      } catch (e) {
        return fallback;
      }
    },
    set(key, value) {
      try {
        localStorage.setItem(key, JSON.stringify(value));
      } catch (e) { /* 저장 실패 시 이번 판 기록만 화면에 보여준다. */ }
    },
    removeOldRankings(keepKey) {
      try {
        Object.keys(localStorage)
          .filter((k) => k.startsWith('bb.rank.') && k !== keepKey)
          .forEach((k) => localStorage.removeItem(k));
      } catch (e) { /* 지우지 못해도 오늘 키와 섞이지 않는다. */ }
    },
  };

  function todayKey() {
    const d = new Date();
    const pad = (n) => String(n).padStart(2, '0');
    return `bb.rank.${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  }

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = canvas.getBoundingClientRect();
    canvas.width = Math.round(rect.width * dpr);
    canvas.height = Math.round(rect.height * dpr);
    ctx.setTransform(canvas.width / W, 0, 0, canvas.height / H, 0, 0);
  }

  function vibrate(kind) {
    const pattern = cfg.vibrate[kind];
    if (pattern && navigator.vibrate) navigator.vibrate(pattern);
  }

  function startGame() {
    const name = nicknameInput.value.trim() || '선수';
    const side = titlePanel.elements.side.value;
    store.set('bb.profile', { name, side });

    game = new BB.Game({ side, onOutcome: vibrate });
    game.playerName = name;
    game.start();
    scoreSaved = false;
    titlePanel.hidden = true;
    overPanel.hidden = true;
    if (document.activeElement) document.activeElement.blur();
  }

  function showGameOver() {
    scoreSaved = true;
    const key = todayKey();
    const entry = { name: game.playerName, runs: game.score, homers: game.homers };
    const entries = BB.rules.mergeBest(store.get(key, []), entry);
    store.set(key, entries);
    store.removeOldRankings(key);

    document.getElementById('final-runs').textContent = game.score;
    document.getElementById('final-homers').textContent = game.homers;

    const list = document.getElementById('ranking');
    list.replaceChildren();
    BB.rules.rankEntries(entries).slice(0, 5).forEach((e) => {
      const li = document.createElement('li');
      if (e.name === entry.name) li.className = 'me';
      const cells = [['rank', e.rank], ['name', e.name], ['score', `${e.runs}점 · 홈런 ${e.homers}`]];
      for (const [cls, value] of cells) {
        const span = document.createElement('span');
        span.className = cls;
        span.textContent = value;
        li.append(span);
      }
      list.append(li);
    });
    overPanel.hidden = false;
  }

  function swing(event) {
    if (game.phase === 'idle' || game.phase === 'over') return;
    event.preventDefault();
    game.swing(event.timeStamp - lastFrame);
  }

  window.addEventListener('keydown', (e) => {
    if (e.code === 'Space' && !e.repeat) swing(e);
  });
  canvas.addEventListener('pointerdown', swing);
  window.addEventListener('resize', resize);

  titlePanel.addEventListener('submit', (e) => {
    e.preventDefault();
    startGame();
  });
  document.getElementById('retry').addEventListener('click', startGame);

  const profile = store.get('bb.profile', null);
  if (profile) {
    nicknameInput.value = profile.name || '';
    if (profile.side === 'left' || profile.side === 'right') titlePanel.elements.side.value = profile.side;
  }

  function frame(now) {
    game.update(now - lastFrame);
    lastFrame = now;
    BB.render(ctx, game);
    if (game.phase === 'over' && !scoreSaved) showGameOver();
    requestAnimationFrame(frame);
  }

  resize();
  requestAnimationFrame(frame);
})();
