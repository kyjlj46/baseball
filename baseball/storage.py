"""프로필과 오늘의 랭킹을 JSON 파일에 저장한다. 저장에 실패해도 게임은 그대로 진행한다."""
import json
import os
from datetime import date
from pathlib import Path
from typing import Optional

from baseball.rules import Entry, merge_best

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "save.json"


class Store:
    def __init__(self, path: Path = DEFAULT_PATH):
        self.path = Path(path)

    def _read(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def _write(self, data: dict) -> None:
        temp = self.path.with_suffix(".tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temp, self.path)
        except OSError:
            pass  # 이번 판 기록만 화면에 보여준다.

    def load_profile(self) -> tuple[str, str]:
        profile = self._read().get("profile")
        if not isinstance(profile, dict):
            return "", "right"
        name = profile.get("name")
        side = profile.get("side")
        return (name if isinstance(name, str) else ""), (side if side in ("left", "right") else "right")

    def save_profile(self, name: str, side: str) -> None:
        data = self._read()
        data["profile"] = {"name": name, "side": side}
        self._write(data)

    def _entries(self, data: dict, today: str) -> list[Entry]:
        # 저장된 날짜가 오늘이 아니면 빈 랭킹으로 시작한다. 이것이 0시 초기화다.
        if data.get("rank_date") != today:
            return []
        entries = []
        for raw in data.get("entries", []):
            try:
                entries.append(Entry(str(raw["name"]), int(raw["runs"]), int(raw["homers"])))
            except (KeyError, TypeError, ValueError):
                continue
        return entries

    def record(self, entry: Entry, today: Optional[date] = None) -> list[Entry]:
        day = (today or date.today()).isoformat()
        data = self._read()
        entries = merge_best(self._entries(data, day), entry)
        data["rank_date"] = day
        data["entries"] = [{"name": e.name, "runs": e.runs, "homers": e.homers} for e in entries]
        self._write(data)
        return entries
