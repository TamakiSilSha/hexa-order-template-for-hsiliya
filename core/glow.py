import os
from PIL import Image

from .config import SHARED_DIR, TARGET_DIR, parse_color

DEFAULT_GLOW_COLORS = {
    "六轉技能": "#FFF085",
    "精通技能": "#85BCFF",
    "強化技能": "#FF8585",
    "共通技能": "#9E3CC2",
    "HEXA屬性": "#3CC281",
}

GLOW_GROUP_EXPANSION = {
    "六轉技能": ["Origin.png", "Ascent.png", "Skill.png"],
    "精通技能": ["M1.png", "M2.png", "M3.png", "M4.png"],
    "強化技能": ["V1.png", "V2.png", "V3.png", "V4.png"],
    "共通技能": [
        "COMMON1.png", "COMMON2.png", "COMMON3.png", "COMMON4.png",
        "COMMON_1.png", "COMMON_2.png", "COMMON_3.png", "COMMON_4.png",
    ],
    "HEXA屬性": [
        "HEXA1.png", "HEXA2.png", "HEXA3.png", "HEXA4.png", "HEXA5.png", "HEXA6.png",
        "HEXA_1.png", "HEXA_2.png", "HEXA_3.png", "HEXA_4.png", "HEXA_5.png", "HEXA_6.png",
    ],
}

REQUIRED_CHAR_GLOW_FILES = {
    "Origin.png", "Ascent.png",
    "M1.png", "M2.png", "M3.png", "M4.png",
    "V1.png", "V2.png", "V3.png", "V4.png",
    "COMMON3.png",
}


def get_glow_rules(config=None):
    if config and isinstance(config.get("glow_colors"), dict):
        raw = config["glow_colors"]
    else:
        raw = DEFAULT_GLOW_COLORS
    rules = {}
    for key, color_str in raw.items():
        rgb = parse_color(color_str)
        if key in GLOW_GROUP_EXPANSION:
            for fn in GLOW_GROUP_EXPANSION[key]:
                rules[fn] = rgb
        else:
            fn = key if key.lower().endswith(".png") else f"{key}.png"
            rules[fn] = rgb
    return rules


def apply_glow_to_image(img, rgb):
    """將 32x32 圖示置中至 38x38 並加上兩層外光暈。"""
    src = img.convert("RGBA").resize((32, 32), Image.Resampling.NEAREST)
    canvas = Image.new("RGBA", (38, 38), (0, 0, 0, 0))
    canvas.paste(src, (3, 3))
    s_px = canvas.load()

    h1 = Image.new("RGBA", (38, 38), (0, 0, 0, 0))
    h1_px = h1.load()
    r, g, b = rgb

    for x in range(38):
        for y in range(38):
            if s_px[x, y][3] >= 100:
                continue
            has_alpha = False
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 38 and 0 <= ny < 38 and s_px[nx, ny][3] > 100:
                        has_alpha = True
                        break
                if has_alpha:
                    break
            if has_alpha:
                h1_px[x, y] = (r, g, b, 216)

    h2 = Image.new("RGBA", (38, 38), (0, 0, 0, 0))
    h2_px = h2.load()
    for x in range(38):
        for y in range(38):
            if s_px[x, y][3] >= 100 or h1_px[x, y][3] > 0:
                continue
            has_h1 = False
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 38 and 0 <= ny < 38 and h1_px[nx, ny][3] > 0:
                        has_h1 = True
                        break
                if has_h1:
                    break
            if has_h1:
                h2_px[x, y] = (r, g, b, 50)

    out = Image.new("RGBA", (38, 38), (0, 0, 0, 0))
    out.alpha_composite(h2)
    out.alpha_composite(h1)
    out.alpha_composite(canvas)
    return out


def apply_glow_to_character(character, config=None):
    """為單一職業資料夾中尚未處理（非 38x38）的技能圖加上外光暈。"""
    char_dir = os.path.join(TARGET_DIR, character)
    glow_rules = get_glow_rules(config)
    processed, skipped, missing = [], [], []

    for filename, rgb in glow_rules.items():
        path = os.path.join(char_dir, filename)
        if not os.path.exists(path):
            if filename in REQUIRED_CHAR_GLOW_FILES:
                missing.append(filename)
            continue
        with Image.open(path) as im:
            if im.size == (38, 38):
                skipped.append(filename)
                continue
            glowed = apply_glow_to_image(im, rgb)
        glowed.save(path, format="PNG")
        processed.append(filename)

    return processed, skipped, missing


def check_glow_warnings(character, sequence_keys):
    """唯讀檢查技能圖是否為 38x38（不會修改任何檔案），回傳提醒清單。"""
    warnings = []
    for key in sorted(sequence_keys):
        target_path = os.path.join(TARGET_DIR, character, f"{key}.png")
        common_path = os.path.join(SHARED_DIR, f"{key}.png")
        img_path = target_path if os.path.exists(target_path) else (
            common_path if os.path.exists(common_path) else None
        )
        if not img_path:
            continue
        try:
            with Image.open(img_path) as im:
                if im.size != (38, 38):
                    warnings.append(
                        f"偵測到 {im.size[0]}x{im.size[1]} 原圖（出圖／預覽時將自動動態加外光暈，不修改原圖）：{img_path}"
                    )
        except Exception:
            pass
    return warnings
