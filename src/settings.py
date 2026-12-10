import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"
IMAGES_DIR = ASSETS_DIR / "images"
SOUNDS_DIR = ASSETS_DIR / "sounds"
HIGHSCORE_FILE = BASE_DIR / "highscore.json"

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
WINDOW_TITLE = "Echoes in the Dark"

COLOR_BG = (10, 15, 24)
COLOR_WALL = (28, 38, 56)
COLOR_TEXT = (220, 242, 255)
COLOR_ACCENT = (0, 220, 255)
COLOR_ECHO = (0, 220, 255)
COLOR_ENEMY = (235, 64, 52)
COLOR_CRYSTAL = (255, 195, 65)
COLOR_DANGER = (255, 95, 95)

PLAYER_SPEED = 260.0
PLAYER_MAX_HP = 100
ECHO_COOLDOWN_MS = 850
ECHO_MAX_RADIUS = 230
ECHO_EXPAND_SPEED = 360.0
ENEMY_SPEED = 115.0
ENEMY_ALERT_SPEED = 185.0
ENEMY_ALERT_TIME = 2.5
CRYSTAL_POINTS = 100
SURVIVAL_POINTS_PER_SEC = 10


def load_save_data() -> dict:
    default_data = {
        "high_score": 0,
        "music_volume": 0.4,
        "sfx_volume": 0.6,
        "control_mode": "keys",  # "keys" или "mouse"
    }
    if not HIGHSCORE_FILE.exists():
        return default_data
    try:
        with HIGHSCORE_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
            if isinstance(data, dict):
                merged = default_data.copy()
                merged.update(data)
                return merged
    except (OSError, json.JSONDecodeError):
        pass
    return default_data


def save_game_data(data: dict) -> None:
    try:
        with HIGHSCORE_FILE.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=4, ensure_ascii=False)
    except OSError:
        pass