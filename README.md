# 풀스윙 야구

정면에서 날아오는 공을 타이밍에 맞춰 치는 야구 게임입니다. 이 저장소에는 Python 데스크톱 버전과 브라우저 버전이 함께 들어 있습니다.

[Claude로 야구 타격 게임 만들기](https://zaemit.ai/blog/claude-game-prompts) 글의 기획을 참고했습니다.

## 버전 선택

| 버전 | 실행 환경 | 주요 경로 |
| --- | --- | --- |
| Python 데스크톱 버전 | Python, pygame-ce, uv | `baseball/` |
| 브라우저 버전 | 웹 브라우저 | `index.html`, `js/`, `css/` |

## Python 데스크톱 버전 실행

`run.bat`을 더블클릭하거나 프로젝트 폴더에서 아래 명령을 실행합니다. 처음 실행할 때 필요한 패키지가 자동으로 설치됩니다. [uv](https://docs.astral.sh/uv/)가 필요합니다.

```sh
uv run python -m baseball
```

VS Code에서는 이 폴더를 연 뒤 터미널에서 `uv sync`를 한 번 실행하고, 실행 및 디버그 메뉴에서 **게임 실행**을 선택해 F5를 누릅니다.

- 스윙: 스페이스바, 클릭, 터치 또는 게임패드 버튼
- 시작 화면: 닉네임 입력, 좌우 방향키로 타석 선택, Enter로 시작
- 3아웃이면 경기 종료, 득점이 곧 점수
- 창이 포커스를 잃으면 일시정지

## 브라우저 버전 실행

`index.html`을 브라우저에서 열면 됩니다. 설치나 빌드는 필요 없습니다. VS Code에서는 실행 및 디버그 메뉴에서 **풀스윙 야구 실행 (Edge)**를 선택하고 F5를 누릅니다.

- 스윙: 스페이스바 또는 화면 터치
- 3아웃이면 경기 종료, 득점이 곧 점수
- 브라우저 테스트 및 밸런스 시뮬레이션: `tests/test.html`을 브라우저로 열기

## 프로젝트 구조

### Python 데스크톱 버전

| 경로 | 역할 |
| --- | --- |
| `baseball/config.py` | 구종, 판정 구간, 레벨 등 밸런스 수치 |
| `baseball/rules.py` | 판정, 진루, 랭킹 규칙 (화면과 무관) |
| `baseball/game.py` | 경기 진행 상태 머신 |
| `baseball/render.py` | 경기 화면, 선수 얼굴, 타격 효과 그리기 |
| `baseball/sound.py` | 효과음 합성 |
| `baseball/ui.py` | 시작 패널과 경기 종료 패널 |
| `baseball/storage.py` | 프로필과 랭킹 저장 (`data/save.json`) |
| `baseball/main.py` | 입력, 화면 전환, 프레임 루프 |
| `baseball/simulate.py` | 실력대별 밸런스 시뮬레이션 |
| `tests/` | 규칙 테스트와 창 없는 앱 흐름 테스트 |
| `pyproject.toml`, `uv.lock` | Python 프로젝트 의존성과 잠금 파일 |

### 브라우저 버전

| 경로 | 역할 |
| --- | --- |
| `js/config.js` | 구종, 판정 구간, 레벨 등 밸런스 수치 |
| `js/rules.js` | 판정, 진루, 랭킹 규칙 (화면과 무관) |
| `js/game.js` | 경기 진행 상태 머신 |
| `js/render.js` | Canvas 그리기 |
| `js/main.js` | 입력, 패널, 저장, 프레임 루프 |
| `css/style.css` | 게임 무대와 HTML 패널 스타일 |
| `index.html` | 게임 화면 및 스크립트 로딩 진입점 |
| `tests/test.html` | 규칙 테스트와 밸런스 시뮬레이션 |

## 구현된 규칙과 차이

두 버전은 공통으로 13종 구종, 4단계 레벨, 타격 타이밍 판정, 주자 진루·득점, 좌타석·우타석 및 일일 랭킹을 구현합니다. 세부 효과와 저장 방식은 버전별로 다를 수 있습니다.

- 타이밍 오차에 따라 홈런, 2루타, 안타, 파울, 헛스윙으로 판정하며 안타와 2루타는 수비에 잡혀 아웃될 수 있습니다.
- 볼에 스윙하면 판정 구간이 좁아지고 안타까지만 나옵니다.
- 레벨은 5, 10, 15점에서 상승하며 레벨이 높을수록 마구 비중이 늘고 판정 구간이 좁아집니다.
- 일일 랭킹은 득점, 홈런 순으로 정렬하며 둘 다 같으면 같은 순위입니다.
- Python 버전은 히트스톱, 섬광·충격파·파편·잔상, 합성 효과음 및 게임패드 진동을 지원합니다. 랭킹과 프로필은 `data/save.json`에 저장됩니다.
- 브라우저 버전은 지원 기기에서 진동과 화면 흔들림을 사용합니다. 랭킹과 프로필은 브라우저 `localStorage`에 저장되므로 다른 기기와 공유되지 않습니다.
- Python 버전은 선수 캐리커처를 그리며 `assets/batter.png`, `assets/pitcher.png`를 넣으면 얼굴을 사진으로 바꿀 수 있습니다. 자세한 내용은 [`assets/README.md`](assets/README.md)를 참고하세요. 브라우저 버전 선수는 Canvas 도형으로 그립니다.

## 난이도 조절

Python 버전은 `baseball/config.py`, 브라우저 버전은 `js/config.js`를 변경합니다.

- Python: `WINDOWS`를 줄이면 더 어렵고, `TIME_SCALE`을 줄이면 공이 빨라집니다. `PITCHES`의 `weights`가 레벨별 구종 등장 비중을 정합니다.
- 브라우저: `windows`를 줄이면 더 어렵고, `timeScale`을 줄이면 공이 빨라집니다. `pitches[].weights`가 레벨별 구종 등장 비중을 정합니다.

Python 버전의 실력대별 시뮬레이션:

```sh
uv run python -m baseball.simulate
```

브라우저 버전은 `tests/test.html`을 열면 테스트와 밸런스 시뮬레이션을 볼 수 있습니다.

## 테스트

Python 테스트:

```sh
uv run python -m unittest discover -s tests -t .
```

브라우저 테스트는 `tests/test.html`을 브라우저에서 엽니다.
