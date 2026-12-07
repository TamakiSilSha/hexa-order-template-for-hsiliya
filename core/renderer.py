import os
from PIL import Image, ImageDraw, ImageFont

from .config import DEFAULT_LAYOUT, OUTPUT_DIR, SHARED_DIR, TARGET_DIR, CharacterError, get_layout
from .glow import apply_glow_to_image, check_glow_warnings
from .parser import check_sequence_logic, get_sequence


def load_shared_resources(font_size=None):
    arrow_path = os.path.join(SHARED_DIR, "arrow.png")
    font_path = os.path.join(SHARED_DIR, "HY.TTF")
    missing = []
    if not os.path.exists(arrow_path):
        missing.append(arrow_path)
    if not os.path.exists(font_path):
        missing.append(font_path)
    if missing:
        raise FileNotFoundError(f"缺少共用素材：{', '.join(missing)}")
    size = font_size if font_size is not None else DEFAULT_LAYOUT["FONT_SIZE"]
    return Image.open(arrow_path), ImageFont.truetype(font_path, size)


def batch(iterable, size):
    lst = list(iterable)
    return [lst[i:i + size] for i in range(0, len(lst), size)]


def get_text_offset(level, layout):
    return layout["TEXT_OFFSET_X_SINGLE"] if int(level) < 10 else layout["TEXT_OFFSET_X_DOUBLE"]


def draw_circle(draw, pos, color):
    draw.ellipse((pos[0], pos[1], pos[0] + 37, pos[1] + 37), fill=color, outline=color)


def draw_cirrec(draw, pos, color):
    draw.ellipse((pos[0], pos[1], pos[0] + 37, pos[1] + 37), fill=color, outline=color)
    draw.ellipse((pos[0] + 14, pos[1], pos[0] + 14 + 37, pos[1] + 37), fill=color, outline=color)
    draw.rectangle((pos[0] + 16, pos[1], pos[0] + 16 + 20, pos[1] + 37), fill=color, outline=color)


def get_skill_position(i, j, layout):
    return (
        layout["START_X"] + j * (layout["SPACING_X"] + layout["IMG_SIZE"]),
        layout["START_Y"] + i * (layout["SPACING_Y"] + layout["IMG_SIZE"]),
    )


def load_skill_images(character, sequence_keys, img_size=None, glow_rules=None):
    size = img_size if img_size is not None else DEFAULT_LAYOUT["IMG_SIZE"]
    skill_img = {}
    errors = []

    for key in sorted(sequence_keys):
        target_path = os.path.join(TARGET_DIR, character, f"{key}.png")
        common_path = os.path.join(SHARED_DIR, f"{key}.png")

        img_path = None
        if os.path.exists(target_path):
            img_path = target_path
        elif os.path.exists(common_path):
            img_path = common_path
        else:
            errors.append(f"找不到圖片：{key}.png（已檢查 {target_path} 與 {common_path}）")
            continue

        try:
            with Image.open(img_path) as im:
                if glow_rules and im.size != (38, 38):
                    rgb = glow_rules.get(f"{key}.png")
                    if rgb is not None:
                        im = apply_glow_to_image(im, rgb)
                skill_img[key] = im.resize((size, size))
        except Exception as e:
            errors.append(f"圖片損毀或無法讀取：{img_path}（{e}）")

    if errors:
        raise CharacterError(errors)

    return skill_img


def validate_character(character, config):
    """檢查單一職業的設定、順序邏輯與圖片是否齊全（不產圖、不改原圖）。"""
    layout = get_layout(config)
    all_seq, colors = get_sequence(character, config)
    sequence_keys = {skill_name for _, skill_name, _ in all_seq}
    load_skill_images(character, sequence_keys, layout["IMG_SIZE"])
    warnings = check_sequence_logic(character, config) + check_glow_warnings(character, sequence_keys)
    return all_seq, colors, warnings


def render_character_images(character, all_sequence, colors, arrow_img, font, layout=None, glow_rules=None):
    """渲染並回傳 PIL Image 清單（不寫檔，供預覽或存檔使用）。"""
    layout = layout or DEFAULT_LAYOUT
    sequence_temp = batch(all_sequence, layout["MAXCOL"])
    sequences = batch(sequence_temp, layout["MAXROW"])

    sequence_keys = {skill_name for _, skill_name, _ in all_sequence}
    skill_img = load_skill_images(character, sequence_keys, layout["IMG_SIZE"], glow_rules=glow_rules)
    output_size = (layout["OUTPUT_WIDTH"], layout["OUTPUT_HEIGHT"])

    images = []
    for sequence in sequences:
        output_img = Image.new(mode="RGBA", size=output_size)

        for i, row in enumerate(sequence):
            for j, (_, skill_name, _) in enumerate(row):
                x, y = get_skill_position(i, j, layout)
                output_img.paste(skill_img[skill_name], (x, y))
                if j != len(row) - 1:
                    output_img.paste(
                        arrow_img,
                        (x + layout["ARROW_OFFSET_X"], y + layout["ARROW_OFFSET_Y"]),
                    )

        draw = ImageDraw.Draw(output_img)
        for i, row in enumerate(sequence):
            for j, (priority, _, level) in enumerate(row):
                x, y = get_skill_position(i, j, layout)
                circle_x = x + layout["CIRCLE_OFFSET_X"]
                circle_y = y + layout["CIRCLE_OFFSET_Y"]
                text_x = circle_x + get_text_offset(level, layout)
                text_y = circle_y + layout["TEXT_OFFSET_Y"]

                if int(level) < 10:
                    draw_circle(draw, (circle_x, circle_y), colors[priority])
                else:
                    draw_cirrec(
                        draw,
                        (x + layout["CIRCLE_RECT_OFFSET_X"], circle_y),
                        colors[priority],
                    )

                draw.text((text_x, text_y), level, fill="white", font=font)

        images.append(output_img)

    return images


def render_character(character, all_sequence, colors, arrow_img, font, layout=None, glow_rules=None):
    images = render_character_images(
        character, all_sequence, colors, arrow_img, font, layout=layout, glow_rules=glow_rules
    )
    output_files = []
    for seq_num, output_img in enumerate(images, start=1):
        out_path = os.path.join(OUTPUT_DIR, f"{character}_強化順序{seq_num}.png")
        output_img.save(out_path)
        output_files.append(out_path)
    return output_files
