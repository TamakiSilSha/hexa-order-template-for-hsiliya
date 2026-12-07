import os
import sys

from core import (
    OUTPUT_DIR,
    TARGET_DIR,
    CharacterError,
    check_glow_warnings,
    check_sequence_logic,
    get_glow_rules,
    get_layout,
    get_sequence,
    load_config,
    load_shared_resources,
    render_character,
)


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    try:
        config = load_config()
        layout = get_layout(config)
        glow_rules = get_glow_rules(config)
        arrow_img, font = load_shared_resources(layout["FONT_SIZE"])
    except Exception as e:
        print(f"[啟動失敗] {e}")
        sys.exit(1)

    if not os.path.isdir(TARGET_DIR):
        print(f"[啟動失敗] 找不到資料夾：{TARGET_DIR}")
        sys.exit(1)

    all_characters = sorted(
        d for d in os.listdir(TARGET_DIR)
        if os.path.isdir(os.path.join(TARGET_DIR, d))
    )

    requested = sys.argv[1:]
    if requested:
        not_found = [c for c in requested if c not in all_characters]
        if not_found:
            print(f"[錯誤] 在 '{TARGET_DIR}/' 找不到以下職業：{', '.join(not_found)}")
            sys.exit(1)
        target_list = requested
    else:
        target_list = all_characters

    succeeded, failed, all_warnings = [], [], []

    for character in target_list:
        try:
            all_seq, colors = get_sequence(character, config)
            sequence_keys = {skill_name for _, skill_name, _ in all_seq}
            warns = check_sequence_logic(character, config) + check_glow_warnings(character, sequence_keys)
            if warns:
                all_warnings.append((character, warns))
            out_files = render_character(
                character, all_seq, colors, arrow_img, font, layout, glow_rules=glow_rules
            )
            succeeded.append((character, len(out_files)))
        except CharacterError as e:
            failed.append((character, e.errors))
        except Exception as e:
            failed.append((character, [f"未預期錯誤：{e}"]))

    print(f"處理完成：成功 {len(succeeded)} 個職業，失敗 {len(failed)} 個職業。")
    if all_warnings:
        print("\n=== 順序邏輯與原圖提醒（不影響出圖）===")
        for character, warns in all_warnings:
            print(f"\n[{character}]")
            for w in warns:
                print(f"  ! {w}")
    if failed:
        print("\n=== 失敗清單 ===")
        for character, errs in failed:
            print(f"\n[{character}]")
            for err in errs:
                print(f"  - {err}")
        sys.exit(1)


if __name__ == "__main__":
    main()
