import tkinter as tk
from tkinter import messagebox, ttk
from PIL import Image, ImageTk

import core
from .utils import LAYOUT_FIELDS


class LayoutTab(ttk.Frame):
    """排版與預覽分頁（調整排版常數並即時產生記憶體預覽圖）。"""

    def __init__(self, parent, app):
        super().__init__(parent, padding=10)
        self.app = app
        self.layout_entries = {}
        self.preview_images = []
        self.preview_index = 0
        self.preview_photo = None
        self._preview_char = ""
        self._build_ui()

    def _build_ui(self):
        split = ttk.Frame(self)
        split.pack(fill="both", expand=True)

        # 左側：排版參數表單
        left_panel = ttk.Frame(split)
        left_panel.pack(side="left", fill="y", padx=(0, 12))

        params_grid = ttk.Frame(left_panel)
        params_grid.pack(fill="x")

        for idx, (key, label) in enumerate(LAYOUT_FIELDS):
            r, c = divmod(idx, 2)
            cell = ttk.Frame(params_grid)
            cell.grid(row=r, column=c, sticky="ew", padx=4, pady=3)
            ttk.Label(cell, text=f"{label}：", width=11, anchor="e").pack(side="left")
            ent = ttk.Entry(cell, width=8, font=("Consolas", 10))
            ent.pack(side="left", padx=(2, 0))
            self.layout_entries[key] = ent

        btns = ttk.Frame(left_panel)
        btns.pack(fill="x", pady=(10, 0))
        ttk.Button(btns, text="產生預覽圖", command=self.update_preview).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="儲存排版設定", command=self.save_layout).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="恢復預設排版", command=self.reset_layout).pack(side="left")

        # 右側：預覽圖顯示區
        right_panel = ttk.Frame(split)
        right_panel.pack(side="left", fill="both", expand=True)

        header = ttk.Frame(right_panel)
        header.pack(fill="x", pady=(0, 4))
        self.info_label = ttk.Label(
            header, text="點擊「產生預覽圖」以即時檢視排版效果", foreground="#555555"
        )
        self.info_label.pack(side="left")

        self.next_btn = ttk.Button(
            header, text="下一頁", width=7, command=lambda: self.switch_page(1), state="disabled"
        )
        self.next_btn.pack(side="right")
        self.prev_btn = ttk.Button(
            header, text="上一頁", width=7, command=lambda: self.switch_page(-1), state="disabled"
        )
        self.prev_btn.pack(side="right", padx=(0, 4))

        self.preview_label = tk.Label(
            right_panel, bg="#1E1E1E", fg="#CCCCCC",
            text="尚無預覽圖", anchor="center", relief="sunken", bd=1
        )
        self.preview_label.pack(fill="both", expand=True)
        self.preview_label.bind("<Configure>", lambda _e: self._render_to_label())

    def load_layout(self, layout_dict):
        for key, ent in self.layout_entries.items():
            ent.delete(0, "end")
            ent.insert(0, str(layout_dict.get(key, core.DEFAULT_LAYOUT[key])))

    def _read_entries(self):
        layout = {}
        errors = []
        label_map = dict(LAYOUT_FIELDS)
        for key, ent in self.layout_entries.items():
            raw = ent.get().strip()
            try:
                val = int(raw)
                if key in ("IMG_SIZE", "FONT_SIZE", "OUTPUT_WIDTH", "OUTPUT_HEIGHT", "MAXCOL", "MAXROW") and val <= 0:
                    raise ValueError("必須大於 0")
                layout[key] = val
            except ValueError as e:
                errors.append(f"排版參數「{label_map[key]}」({key}) 數值錯誤：'{raw}'（{e}）")
        if errors:
            raise core.CharacterError(errors)
        return layout

    def save_layout(self):
        try:
            layout = self._read_entries()
        except core.CharacterError as e:
            messagebox.showerror("排版參數錯誤", "\n".join(e.errors))
            return
        self.app.config_data["layout"] = layout
        core.save_config(self.app.config_data)
        self.app.log(f"[已儲存] 排版參數已更新至 {core.CONFIG_PATH}", "ok")

    def reset_layout(self):
        self.load_layout(core.DEFAULT_LAYOUT)
        self.app.log("[已重設] 排版參數已恢復為預設值（請按「儲存排版設定」寫入設定檔）", "info")

    def update_preview(self):
        if not self.app.characters:
            messagebox.showinfo("提示", "找不到任何職業資料夾。")
            return
        char = self.app.characters[0] if self.app.is_global_selected() else self.app.target_var.get()
        try:
            layout = self._read_entries()
            config = dict(self.app.config_data)
            config["layout"] = layout
            config["colors"] = list(self.app.color_tab.current_colors)
            config["glow_colors"] = dict(self.app.glow_tab.current_glow_colors)
            glow_rules = core.get_glow_rules(config)
            arrow_img, font = core.load_shared_resources(layout["FONT_SIZE"])
            all_seq, colors = core.get_sequence(char, config)
            if not self.app.is_global_selected():
                colors = core.parse_colors(self.app.color_tab.current_colors, "目前畫面顏色")
            self.preview_images = core.render_character_images(
                char, all_seq, colors, arrow_img, font, layout, glow_rules=glow_rules
            )
            self.preview_index = 0
            self._update_controls(char)
            self._render_to_label()
            self.app.log(f"[預覽完成] 已產生 {char} 預覽圖（共 {len(self.preview_images)} 頁）", "ok")
        except core.CharacterError as e:
            self.app.log(f"[預覽失敗] {char}：", "err", clear=True)
            for err in e.errors:
                self.app.log(f"  - {err}", "err")
        except Exception as e:
            self.app.log(f"[預覽失敗] {e}", "err", clear=True)

    def _update_controls(self, char=None):
        total = len(self.preview_images)
        if total == 0:
            self.prev_btn.configure(state="disabled")
            self.next_btn.configure(state="disabled")
            return
        if char:
            self._preview_char = char
        self.info_label.configure(
            text=f"預覽對象：{self._preview_char}（第 {self.preview_index + 1} / {total} 頁）"
        )
        self.prev_btn.configure(state="normal" if self.preview_index > 0 else "disabled")
        self.next_btn.configure(state="normal" if self.preview_index < total - 1 else "disabled")

    def switch_page(self, delta):
        if not self.preview_images:
            return
        new_idx = self.preview_index + delta
        if 0 <= new_idx < len(self.preview_images):
            self.preview_index = new_idx
            self._update_controls()
            self._render_to_label()

    def _render_to_label(self):
        if not self.preview_images:
            return
        img = self.preview_images[self.preview_index]
        w = max(self.preview_label.winfo_width() - 8, 240)
        h = max(self.preview_label.winfo_height() - 8, 135)
        scale = min(w / img.width, h / img.height)
        new_w = max(1, int(img.width * scale))
        new_h = max(1, int(img.height * scale))

        bg = Image.new("RGBA", (new_w, new_h), (30, 30, 30, 255))
        resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        bg.alpha_composite(resized)
        self.preview_photo = ImageTk.PhotoImage(bg)
        self.preview_label.configure(image=self.preview_photo, text="")
