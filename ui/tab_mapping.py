import json
import os
from tkinter import messagebox, ttk

import core
from .utils import SKILL_SLOTS


class MappingTab(ttk.Frame):
    """技能簡稱分頁（編輯單一職業的 M1~M4 / V1~V4）。"""

    def __init__(self, parent, app):
        super().__init__(parent, padding=10)
        self.app = app
        self.slot_entries = {}
        self.extra_mapping_keys = {}
        self._build_ui()

    def _build_ui(self):
        self.hint_label = ttk.Label(
            self,
            text="請在上方下拉選單選擇單一職業，即可編輯該職業的 M1~M4、V1~V4 技能簡稱。",
            foreground="#666666",
        )
        self.hint_label.pack(anchor="w", pady=(0, 8))

        grid_frame = ttk.Frame(self)
        grid_frame.pack(fill="x")

        for i, slot in enumerate(SKILL_SLOTS):
            r, c = divmod(i, 4)
            cell = ttk.Frame(grid_frame)
            cell.grid(row=r, column=c, sticky="ew", padx=6, pady=6)
            grid_frame.columnconfigure(c, weight=1)
            ttk.Label(cell, text=f"{slot}：", width=5).pack(side="left")
            ent = ttk.Entry(cell, font=("Microsoft JhengHei UI", 10))
            ent.pack(side="left", fill="x", expand=True)
            self.slot_entries[slot] = ent

        btn_row = ttk.Frame(self)
        btn_row.pack(fill="x", pady=(10, 0))
        self.save_btn = ttk.Button(btn_row, text="儲存技能簡稱", command=self.save_mapping)
        self.save_btn.pack(side="right")

    def set_global_mode(self):
        self.hint_label.configure(
            text="請在上方下拉選單選擇單一職業，即可編輯該職業的 M1~M4、V1~V4 技能簡稱。"
        )
        self.extra_mapping_keys = {}
        for ent in self.slot_entries.values():
            ent.configure(state="normal")
            ent.delete(0, "end")
            ent.configure(state="disabled")
        self.save_btn.configure(state="disabled")

    def load_character(self, char, char_mapping):
        mapping_path = os.path.join(core.TARGET_DIR, char, "mapping.json")
        self.hint_label.configure(text=f"正在編輯：{mapping_path}")
        reverse_map = {}
        self.extra_mapping_keys = {}
        for k, v in char_mapping.items():
            if k == "colors":
                continue
            if v in SKILL_SLOTS:
                reverse_map[v] = k
            else:
                self.extra_mapping_keys[k] = v

        for slot, ent in self.slot_entries.items():
            ent.configure(state="normal")
            ent.delete(0, "end")
            if slot in reverse_map:
                ent.insert(0, reverse_map[slot])
        self.save_btn.configure(state="normal")

    def get_live_mapping(self):
        """回傳目前畫面上輸入的簡稱對應（供強化順序即時檢查使用）。"""
        mapping = {}
        for slot, ent in self.slot_entries.items():
            name = ent.get().strip()
            if name:
                mapping[name] = slot
        for k, v in self.extra_mapping_keys.items():
            if k not in mapping:
                mapping[k] = v
        return mapping

    def save_mapping(self):
        if self.app.is_global_selected():
            return
        char = self.app.target_var.get()
        mapping_path = os.path.join(core.TARGET_DIR, char, "mapping.json")

        existing = {}
        if os.path.exists(mapping_path):
            try:
                with open(mapping_path, "r", encoding="utf-8") as f:
                    existing = json.load(f)
            except Exception:
                existing = {}

        new_mapping = {}
        for slot in SKILL_SLOTS:
            name = self.slot_entries[slot].get().strip()
            if name:
                if name in new_mapping:
                    messagebox.showwarning("簡稱重複", f"簡稱 '{name}' 重複指定給多個技能，請修正後再儲存。")
                    return
                new_mapping[name] = slot

        for k, v in self.extra_mapping_keys.items():
            if k not in new_mapping:
                new_mapping[k] = v

        if "colors" in existing:
            new_mapping["colors"] = existing["colors"]

        with open(mapping_path, "w", encoding="utf-8") as f:
            json.dump(new_mapping, f, ensure_ascii=False, indent=4)
        self.app.log(f"[已儲存] {char} 的技能簡稱已寫入 {mapping_path}", "ok")
