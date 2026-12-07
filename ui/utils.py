import core

GLOBAL_OPTION = "【全域預設（所有職業）】"
STAGE_LABELS = ["加成最高", "加成次高", "加成三高", "加成後段"]
SKILL_SLOTS = ["M1", "M2", "M3", "M4", "V1", "V2", "V3", "V4"]
GLOW_CATEGORIES = [
    ("六轉技能", "1. 六轉技能\n"),
    ("精通技能", "2. 精通技能\n(M1 ~ M4)"),
    ("強化技能", "3. 強化技能\n(V1 ~ V4)"),
    ("共通技能", "4. 共通技能\n(COMMON)"),
    ("HEXA屬性", "5. HEXA屬性\n(HEXA1 ~ 6)"),
]
COMMON_GROUPS = ["六轉技能", "HEXA屬性", "共通技能"]
LAYOUT_FIELDS = [
    ("START_X", "起始 X"),
    ("START_Y", "起始 Y"),
    ("SPACING_X", "水平間距"),
    ("SPACING_Y", "垂直間距"),
    ("IMG_SIZE", "圖示尺寸"),
    ("FONT_SIZE", "字體大小"),
    ("ARROW_OFFSET_X", "箭頭偏移 X"),
    ("ARROW_OFFSET_Y", "箭頭偏移 Y"),
    ("CIRCLE_OFFSET_X", "圓圈偏移 X"),
    ("CIRCLE_OFFSET_Y", "圓圈偏移 Y"),
    ("CIRCLE_RECT_OFFSET_X", "雙位數圓框 X"),
    ("TEXT_OFFSET_Y", "文字偏移 Y"),
    ("TEXT_OFFSET_X_SINGLE", "單位數文字 X"),
    ("TEXT_OFFSET_X_DOUBLE", "雙位數文字 X"),
    ("OUTPUT_WIDTH", "畫布寬度"),
    ("OUTPUT_HEIGHT", "畫布高度"),
    ("MAXCOL", "每列個數"),
    ("MAXROW", "每頁列數"),
]


def rgb_to_hex(rgb):
    return f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def normalize_color_to_hex(color_str):
    return rgb_to_hex(core.parse_color(color_str))


def infer_common_group(target_name):
    t = str(target_name).upper()
    if t.startswith("HEXA"):
        return "HEXA屬性"
    if t.startswith("COMMON"):
        return "共通技能"
    return "六轉技能"
