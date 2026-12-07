import json
import os

# 路徑常數
SHARED_DIR = "共用素材"
TARGET_DIR = "目標"
OUTPUT_DIR = "結果"
CONFIG_PATH = "config.json"

# 預設排版常數（可於 config.json 的 "layout" 區塊覆寫）
DEFAULT_LAYOUT = {
    "START_X": 133,
    "START_Y": 203,
    "SPACING_X": 51,
    "SPACING_Y": 36,
    "IMG_SIZE": 80,
    "ARROW_OFFSET_X": 83,
    "ARROW_OFFSET_Y": 30,
    "CIRCLE_OFFSET_X": 22,
    "CIRCLE_OFFSET_Y": 62,
    "CIRCLE_RECT_OFFSET_X": 15,
    "TEXT_OFFSET_X_SINGLE": 8,
    "TEXT_OFFSET_X_DOUBLE": -2,
    "TEXT_OFFSET_Y": 2,
    "FONT_SIZE": 34,
    "OUTPUT_WIDTH": 1920,
    "OUTPUT_HEIGHT": 1080,
    "MAXCOL": 13,
    "MAXROW": 7,
}


class CharacterError(Exception):
    """單一職業處理失敗時拋出，內含精準錯誤清單。"""

    def __init__(self, errors):
        self.errors = errors if isinstance(errors, list) else [errors]
        super().__init__("\n".join(self.errors))


def get_layout(config=None):
    layout = dict(DEFAULT_LAYOUT)
    if config and isinstance(config.get("layout"), dict):
        for k, v in config["layout"].items():
            if k in layout:
                layout[k] = int(v)
    return layout


def parse_color(color_str):
    """支援 'R,G,B' 與 '#RRGGBB' 兩種格式。"""
    s = str(color_str).strip()
    if s.startswith("#"):
        hex_str = s[1:]
        if len(hex_str) != 6:
            raise ValueError(f"色碼長度應為 6 碼（例如 #64B875），目前為 '{s}'")
        return (int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16))

    parts = [p.strip() for p in s.split(",")]
    if len(parts) != 3:
        raise ValueError(f"應為 'R,G,B' 或 '#RRGGBB'，目前為 '{s}'")
    rgb = tuple(int(p) for p in parts)
    if any(v < 0 or v > 255 for v in rgb):
        raise ValueError(f"RGB 數值需介於 0~255，目前為 '{s}'")
    return rgb


def parse_colors(color_list, source_label):
    if not color_list or not isinstance(color_list, list):
        raise CharacterError(f"[{source_label}] 沒有設定 colors 陣列")
    parsed = []
    errors = []
    for idx, c in enumerate(color_list, start=1):
        try:
            parsed.append(parse_color(c))
        except ValueError as e:
            errors.append(f"[{source_label}] 第 {idx} 個顏色格式錯誤：{e}")
    if errors:
        raise CharacterError(errors)
    return parsed


def load_config():
    if not os.path.exists(CONFIG_PATH):
        raise FileNotFoundError(f"找不到全域設定檔：{CONFIG_PATH}")
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"{CONFIG_PATH} JSON 格式錯誤（第 {e.lineno} 行、第 {e.colno} 字元）：{e.msg}"
        )


def save_config(config_data):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config_data, f, ensure_ascii=False, indent=4)
