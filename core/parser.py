import json
import os
import re

from .config import CONFIG_PATH, TARGET_DIR, CharacterError, parse_colors

SKILL_LEVEL_RE = re.compile(r"^(.+?)(\d+)$")


def get_sequence(character, config):
    char_dir = os.path.join(TARGET_DIR, character)
    mapping_path = os.path.join(char_dir, "mapping.json")
    seq_path = os.path.join(char_dir, "順序.txt")

    errors = []
    if not os.path.exists(mapping_path):
        errors.append(f"缺少檔案：{mapping_path}")
    if not os.path.exists(seq_path):
        errors.append(f"缺少檔案：{seq_path}")
    if errors:
        raise CharacterError(errors)

    try:
        with open(mapping_path, "r", encoding="utf-8") as f:
            char_mapping = json.load(f)
    except json.JSONDecodeError as e:
        raise CharacterError(
            f"{mapping_path} JSON 格式錯誤（第 {e.lineno} 行、第 {e.colno} 字元）：{e.msg}"
        )

    if "colors" in char_mapping:
        colors = parse_colors(char_mapping["colors"], mapping_path)
    else:
        colors = parse_colors(config.get("colors", []), CONFIG_PATH)

    merged_mapping = dict(config.get("common_mapping", {}))
    merged_mapping.update(char_mapping)

    with open(seq_path, "r", encoding="utf-8") as in_file:
        raw_lines = [line.strip() for line in in_file.readlines() if line.strip()]

    if len(raw_lines) < 2:
        raise CharacterError(f"{seq_path} 內容不足，請確認有標題行與順序行")

    all_sequence = []
    unknown_skills = {}
    format_errors = []
    priority = 0

    for i in range(1, len(raw_lines), 2):
        section_title = raw_lines[i - 1]
        line = raw_lines[i]
        items = [item.strip() for item in line.split("➜") if item.strip()]
        for pos, item in enumerate(items, start=1):
            m = SKILL_LEVEL_RE.match(item)
            if not m:
                format_errors.append(
                    f"{seq_path} [{section_title}] 第 {pos} 項 '{item}' 格式錯誤（應為「簡稱+數字」，例如 魔力1）"
                )
                continue
            skill, level = m.group(1), m.group(2)
            if skill == "屬性":
                all_sequence.append((priority, f"HEXA{level}", "20"))
            elif skill in merged_mapping:
                all_sequence.append((priority, merged_mapping[skill], level))
            else:
                unknown_skills.setdefault(skill, []).append(f"[{section_title}] 第 {pos} 項 '{item}'")
        priority += 1

    if format_errors:
        errors.extend(format_errors)

    if unknown_skills:
        for skill, locs in unknown_skills.items():
            sample = "、".join(locs[:3])
            more = f" 等共 {len(locs)} 處" if len(locs) > 3 else ""
            errors.append(
                f"{mapping_path} 找不到簡稱 '{skill}'（出現於 {sample}{more}）"
            )

    if priority > len(colors):
        errors.append(
            f"{seq_path} 共有 {priority} 個優先度分段，但 colors 只設定了 {len(colors)} 個顏色"
        )

    if errors:
        raise CharacterError(errors)

    return all_sequence, colors


def check_sequence_logic(character, config):
    """檢查順序.txt 的邏輯（不連續相同技能、等級嚴格遞增、屬性不重複、最後等級須為 30），回傳問題清單。"""
    char_dir = os.path.join(TARGET_DIR, character)
    mapping_path = os.path.join(char_dir, "mapping.json")
    seq_path = os.path.join(char_dir, "順序.txt")

    with open(mapping_path, "r", encoding="utf-8") as f:
        char_mapping = json.load(f)
    merged_mapping = dict(config.get("common_mapping", {}))
    merged_mapping.update(char_mapping)

    with open(seq_path, "r", encoding="utf-8") as f:
        raw_lines = [line.strip() for line in f.readlines() if line.strip()]

    issues = []
    prev_entry = None
    last_seen = {}

    for i in range(1, len(raw_lines), 2):
        section = raw_lines[i - 1]
        items = [item.strip() for item in raw_lines[i].split("➜") if item.strip()]
        for pos, item in enumerate(items, start=1):
            m = SKILL_LEVEL_RE.match(item)
            if not m:
                continue
            skill, level_str = m.group(1), m.group(2)
            if skill == "屬性":
                skill_key = f"HEXA{level_str}"
                lv = 20
            elif skill in merged_mapping:
                skill_key = merged_mapping[skill]
                lv = int(level_str)
            else:
                continue

            cur_loc = f"[{section}] 第 {pos} 項 '{item}'"
            if prev_entry and prev_entry[0] == skill_key:
                prev_loc = f"[{prev_entry[1]}] 第 {prev_entry[2]} 項 '{prev_entry[3]}'"
                issues.append(f"連續出現相同技能：{prev_loc} ➜ {cur_loc}")

            if skill_key in last_seen:
                prev_lv, p_sec, p_pos, p_item = last_seen[skill_key]
                prev_loc = f"[{p_sec}] 第 {p_pos} 項 '{p_item}'"
                if skill_key.startswith("HEXA"):
                    issues.append(f"重複出現屬性技能：{prev_loc} 與 {cur_loc}")
                elif lv < prev_lv:
                    issues.append(f"技能等級倒退：{prev_loc} → {cur_loc}")
                elif lv == prev_lv:
                    issues.append(f"技能等級重複：{prev_loc} → {cur_loc}")

            prev_entry = (skill_key, section, pos, item)
            last_seen[skill_key] = (lv, section, pos, item)

    for skill_key, (lv, section, pos, item) in last_seen.items():
        if not skill_key.startswith("HEXA") and lv != 30:
            loc = f"[{section}] 第 {pos} 項 '{item}'"
            issues.append(f"技能最終等級非 30：{loc}（最後記錄為 {lv} 等）")

    return issues
