// 게임 밸런스 수치. 난이도를 바꿀 때는 이 파일만 고치면 된다.
window.BB = window.BB || {};

BB.config = {
  moundMeters: 18.44,
  timeScale: 1.7, // 실제 비행시간 대비 배율. 낮출수록 공이 빨라진다.

  readyMs: 700,
  windupMs: 750,
  resultMs: 1400,
  swingContactMs: 70, // 키를 누른 뒤 방망이가 공 위치에 닿기까지의 시간
  swingTotalMs: 260,

  // 타이밍 오차(ms)별 판정. 위에서부터 먼저 맞는 값을 적용한다.
  windows: { homer: 10, double: 22, single: 42, foul: 80 },
  levelWindowScale: [1, 0.9, 0.8, 0.7],
  ballZoneWindowScale: 0.6, // 볼에 스윙하면 판정 구간이 좁아지고 안타까지만 나온다.
  fieldedOut: { single: 0.3, double: 0.15 }, // 맞혀도 수비에 잡힐 확률

  levelThresholds: [5, 10, 15], // 이 득점에 도달하면 레벨 상승 (최대 4)
  maxOuts: 3,

  shake: { single: 4, double: 9, homer: 18 },
  vibrate: { single: [30], double: [70], homer: [150, 50, 200] },

  // weights: 레벨 1~4에서 뽑힐 비중. strike: 스트라이크존에 들어올 확률.
  // profile: linear 등속 / accel 갈수록 가속 / decel 갈수록 감속
  pitches: [
    { id: 'fastball', name: '직구', kmh: 146, strike: 0.65, weights: [6, 4, 3, 2] },
    { id: 'twoseam', name: '투심', kmh: 140, strike: 0.65, breakX: 120, weights: [3, 3, 2, 1] },
    { id: 'cutter', name: '커터', kmh: 136, strike: 0.6, breakX: 140, weights: [2, 3, 2, 1] },
    { id: 'slider', name: '슬라이더', kmh: 128, strike: 0.55, breakX: 300, weights: [1, 3, 3, 2] },
    { id: 'curve', name: '커브', kmh: 112, strike: 0.55, breakY: -300, weights: [1, 3, 3, 2] },
    { id: 'change', name: '체인지업', kmh: 118, strike: 0.55, profile: 'decel', weights: [1, 3, 3, 2] },
    { id: 'fork', name: '포크', kmh: 128, strike: 0.5, breakY: -200, weights: [0, 2, 3, 2] },
    { id: 'knuckle', name: '너클볼', kmh: 105, strike: 0.6, wobble: 90, weights: [0, 1, 2, 2] },
    { id: 'ghost', name: '고스트공', kmh: 140, strike: 0.7, ghost: true, weights: [0, 0, 2, 3] },
    { id: 'accel', name: '가속 마구', kmh: 120, strike: 0.7, profile: 'accel', weights: [0, 0, 2, 3] },
    { id: 'decel', name: '감속 마구', kmh: 155, strike: 0.7, profile: 'decel', weights: [0, 0, 2, 3] },
    { id: 'zigzag', name: '지그재그 마구', kmh: 125, strike: 0.7, zigzag: 420, weights: [0, 0, 1, 3] },
    { id: 'light', name: '광속구', kmh: 400, strike: 0.9, weights: [0, 0, 1, 3] },
  ],
};
