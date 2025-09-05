import json
from pathlib import Path
from typing import Dict, Any
from datetime import datetime


def _scores_path() -> Path:
    root = Path(__file__).resolve().parents[1]
    data_dir = root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "scores.json"


def load_scores() -> Dict[str, Any]:
    p = _scores_path()
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    # default structure
    return {"wins": {"white": 0, "black": 0, "green": 0}, "games": []}


def save_scores(data: Dict[str, Any]) -> None:
    p = _scores_path()
    try:
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def record_result(winner: str, board_mode: str, game_mode: str, moves: int, duration_sec: float, players: list[str]) -> Dict[str, Any]:
    data = load_scores()
    data.setdefault("wins", {}).setdefault("white", 0)
    data["wins"].setdefault("black", 0)
    data["wins"].setdefault("green", 0)
    if winner in data["wins"]:
        data["wins"][winner] += 1
    game = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "winner": winner,
        "board": board_mode,
        "mode": game_mode,
        "moves": moves,
        "duration_sec": round(duration_sec, 2),
        "players": players,
    }
    games = data.setdefault("games", [])
    games.append(game)
    # keep last 1000
    if len(games) > 1000:
        data["games"] = games[-1000:]
    save_scores(data)
    return data

