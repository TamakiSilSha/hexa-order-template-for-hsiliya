import json
import os
import tkinter as tk
from tkinter import colorchooser, ttk

import core
from .utils import GLOW_CATEGORIES, STAGE_LABELS, normalize_color_to_hex


class PriorityColorTab(ttk.Frame):
    """優先度顏色分頁（支援全域與單一職業覆寫，直接輸入純色碼或點色塊開調色盤）。"""

    def __init__(self, parent, app):
        super().__init__(parent, padding=10)
        self.app = app
        self.current_colors = ["#64B875", "#B4B53E", "#9E403F", "#000000"]
        self.color_buttons = []
        self.color_entries = []
        self._build_ui()

    def _build_ui(self):
        ttk.Label(
            self,
            text="直接輸入 #色碼 或點擊色塊開啟調色盤（上方選全域時修改預設，選單一職業時可自訂該職業顏色）：",
            foreground="#555555",
        ).pack(anchor="w", pady=(0, 12))

        swatches_row = ttk.Frame(self)
        swatches_row.pack(fill="x", pady=(0, 12))

        for idx, label in enumerate(STAGE_LABELS):
            col = ttk.Frame(swatches_row)
            col.pack(side="left", expand=True, fill="x", padx=6)
            ttk.Label(col, text=label, anchor="center").pack(fill="x")
            btn = tk.Button(
                col, text="", relief="groove", bd=2, height=2,
                command=lambda i=idx: self.pick_color(i),
            )
            btn.pack(fill="x", pady=(6, 3))
            ent = ttk.Entry(col, font=("Consolas", 10), justify="center")
            ent.pack(fill="x")
            ent.bind("<KeyRelease>", lambda _e, i=idx: self._on_hex_edit(i))
            self.color_buttons.append(btn)
            self.color_entries.append(ent)

        actions = ttk.Frame(self)
        actions.pack(fill="x", pady=(6, 0))

        self.mode_label = ttk.Label(actions, text="", foreground="#333333")
        self.mode_label.pack(side="left")

        self.reset_btn = ttk.Button(actions, text="恢復全域預設", command=self.reset_char_colors)
        self.reset_btn.pack(side="right", padx=(6, 0))

        ttk.Button(actions, text="儲存顏色設定", command=self.save_colors).pack(side="right")

    def _refresh_swatches(self):
        for idx, btn in enumerate(self.color_buttons):
            hx = self.current_colors[idx] if idx < len(self.current_colors) else "#000000"
            btn.configure(bg=hx, activebackground=hx)
            ent = self.color_entries[idx]
            if ent.get().strip().upper() != hx:
                ent.delete(0, "end")
                ent.insert(0, hx)

    def _on_hex_edit(self, idx):
        raw = self.color_entries[idx].get().strip()
        hx = raw if raw.startswith("#") else f"#{raw}"
        if len(hx) == 7:
            try:
                core.parse_color(hx)
                hx = hx.upper()
                self.current_colors[idx] = hx
                self.color_buttons[idx].configure(bg=hx, activebackground=hx)
            except ValueError:
                pass

    def load_global(self, default_colors):
        self.current_colors = list(default_colors)
        self._refresh_swatches()
        self.mode_label.configure(text="目前編輯：全域預設顏色（寫入 config.json）")
        self.reset_btn.configure(state="disabled")

    def load_character(self, char, char_mapping, default_colors):
        if "colors" in char_mapping:
            try:
                self.current_colors = [normalize_color_to_hex(c) for c in char_mapping["colors"]]
            except Exception:
                self.current_colors = list(default_colors)
            self.mode_label.configure(text=f"目前編輯：{char}（已自訂專屬顏色）")
            self.reset_btn.configure(state="normal")
        else:
            self.current_colors = list(default_colors)
            self.mode_label.configure(text=f"目前編輯：{char}（沿用全域預設）")
            self.reset_btn.configure(state="disabled")
        self._refresh_swatches()

    def pick_color(self, idx):
        initial = self.current_colors[idx] if idx < len(self.current_colors) else "#000000"
        _, hex_code = colorchooser.askcolor(
            color=initial, title=f"選擇「{STAGE_LABELS[idx]}」的顏色"
        )
        if hex_code:
            self.current_colors[idx] = hex_code.upper()
            self._refresh_swatches()

    def save_colors(self):
        if self.app.is_global_selected():
            self.app.config_data["colors"] = list(self.current_colors)
            core.save_config(self.app.config_data)
            self.app.log(f"[已儲存] 全域預設顏色已更新至 {core.CONFIG_PATH}", "ok")
        else:
            char = self.app.target_var.get()
            mapping_path = os.path.join(core.TARGET_DIR, char, "mapping.json")
            data = {}
            if os.path.exists(mapping_path):
                with open(mapping_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            data["colors"] = list(self.current_colors)
            with open(mapping_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
            self.mode_label.configure(text=f"目前編輯：{char}（已自訂專屬顏色）")
            self.reset_btn.configure(state="normal")
            self.app.log(f"[已儲存] {char} 的專屬顏色已寫入 {mapping_path}", "ok")

    def reset_char_colors(self):
        if self.app.is_global_selected():
            return
        char = self.app.target_var.get()
        mapping_path = os.path.join(core.TARGET_DIR, char, "mapping.json")
        if os.path.exists(mapping_path):
            with open(mapping_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if "colors" in data:
                del data["colors"]
                with open(mapping_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=4)
        self.app.on_target_changed()
        self.app.log(f"[已恢復] {char} 已恢復使用全域預設顏色", "info")


class GlowColorTab(ttk.Frame):
    """外光暈設定分頁（5 大類別各 1 色塊 + 純色碼輸入）。"""

    def __init__(self, parent, app):
        super().__init__(parent, padding=10)
        self.app = app
        self.current_glow_colors = dict(core.DEFAULT_GLOW_COLORS)
        self.glow_buttons = {}
        self.glow_entries = {}
        self._build_ui()

    def _build_ui(self):
        ttk.Label(
            self,
            text="直接輸入 #色碼 或點擊色塊開啟調色盤調整 5 種技能類別的外光暈顏色（儲存在 config.json）：",
            foreground="#555555",
        ).pack(anchor="w", pady=(0, 12))

        row = ttk.Frame(self)
        row.pack(fill="x", pady=(0, 12))

        for key, label in GLOW_CATEGORIES:
            col = ttk.Frame(row)
            col.pack(side="left", expand=True, fill="x", padx=6)
            ttk.Label(col, text=label, anchor="center", justify="center").pack(fill="x")
            btn = tk.Button(
                col, text="", relief="groove", bd=2, height=2,
                command=lambda k=key: self.pick_color(k),
            )
            btn.pack(fill="x", pady=(6, 3))
            ent = ttk.Entry(col, font=("Consolas", 10), justify="center")
            ent.pack(fill="x")
            ent.bind("<KeyRelease>", lambda _e, k=key: self._on_hex_edit(k))
            self.glow_buttons[key] = btn
            self.glow_entries[key] = ent

        actions = ttk.Frame(self)
        actions.pack(fill="x", pady=(6, 0))
        ttk.Button(actions, text="儲存光暈顏色", command=self.save_colors).pack(side="right")
        ttk.Button(actions, text="恢復預設光暈", command=self.reset_colors).pack(side="right", padx=(0, 6))

    def load_from_config(self, config_data):
        raw = config_data.get("glow_colors")
        if not isinstance(raw, dict):
            raw = {}
        self.current_glow_colors = {}
        for key, default_hx in core.DEFAULT_GLOW_COLORS.items():
            try:
                self.current_glow_colors[key] = normalize_color_to_hex(raw.get(key, default_hx))
            except Exception:
                self.current_glow_colors[key] = default_hx
        self._refresh_swatches()

    def _refresh_swatches(self):
        for key, btn in self.glow_buttons.items():
            hx = self.current_glow_colors.get(key, "#000000")
            btn.configure(bg=hx, activebackground=hx)
            ent = self.glow_entries[key]
            if ent.get().strip().upper() != hx:
                ent.delete(0, "end")
                ent.insert(0, hx)

    def _on_hex_edit(self, key):
        raw = self.glow_entries[key].get().strip()
        hx = raw if raw.startswith("#") else f"#{raw}"
        if len(hx) == 7:
            try:
                core.parse_color(hx)
                hx = hx.upper()
                self.current_glow_colors[key] = hx
                self.glow_buttons[key].configure(bg=hx, activebackground=hx)
            except ValueError:
                pass

    def pick_color(self, key):
        initial = self.current_glow_colors.get(key, "#FFFFFF")
        _, hex_code = colorchooser.askcolor(color=initial, title=f"選擇「{key}」外光暈顏色")
        if hex_code:
            self.current_glow_colors[key] = hex_code.upper()
            self._refresh_swatches()

    def save_colors(self):
        self.app.config_data["glow_colors"] = dict(self.current_glow_colors)
        self.app.config_data.pop("glow_groups", None)
        core.save_config(self.app.config_data)
        self.app.log(f"[已儲存] 外光暈顏色已更新至 {core.CONFIG_PATH}", "ok")

    def reset_colors(self):
        self.current_glow_colors = dict(core.DEFAULT_GLOW_COLORS)
        self._refresh_swatches()
        self.app.log("[已重設] 外光暈顏色已恢復預設值（請按「儲存光暈顏色」寫入設定檔）", "info")
