import tkinter as tk
from tkinter import messagebox, ttk

import core
from .utils import COMMON_GROUPS, infer_common_group


class CommonMappingTab(ttk.Frame):
    """共用簡稱分頁（分組輸入格樣式，支援修改圖檔名與簡稱）。"""

    def __init__(self, parent, app):
        super().__init__(parent, padding=10)
        self.app = app
        self.common_items = []
        self.common_entries = []
        self._build_ui()

    def _build_ui(self):
        ttk.Label(
            self,
            text="直接編輯全職業共用的技能簡稱（留空或按 × 可移除，完成後按「儲存共用簡稱」）：",
            foreground="#555555",
        ).pack(anchor="w", pady=(0, 6))

        self.groups_frame = ttk.Frame(self)
        self.groups_frame.pack(fill="both", expand=True)

        edit_row = ttk.Frame(self)
        edit_row.pack(fill="x", pady=(8, 0))

        ttk.Label(edit_row, text="新增項目 → 分組：").pack(side="left")
        self.group_var = tk.StringVar(value=COMMON_GROUPS[0])
        ttk.Combobox(
            edit_row, textvariable=self.group_var,
            values=COMMON_GROUPS, state="readonly", width=10,
        ).pack(side="left", padx=(2, 8))

        ttk.Label(edit_row, text="圖檔名：").pack(side="left")
        self.target_entry = ttk.Entry(edit_row, width=12, font=("Consolas", 10))
        self.target_entry.pack(side="left", padx=(2, 8))

        ttk.Label(edit_row, text="簡稱：").pack(side="left")
        self.abbr_entry = ttk.Entry(edit_row, width=10, font=("Microsoft JhengHei UI", 10))
        self.abbr_entry.pack(side="left", padx=(2, 6))

        ttk.Button(edit_row, text="加入", command=self.add_item).pack(side="left")
        ttk.Button(edit_row, text="儲存共用簡稱", command=self.save_mapping).pack(side="right")

    def load_from_config(self, config_data):
        cm = config_data.get("common_mapping", {})
        saved_groups = config_data.get("common_mapping_groups", {})
        if not isinstance(saved_groups, dict):
            saved_groups = {}

        self.common_items = []
        for abbr, target in cm.items():
            grp = saved_groups.get(abbr)
            if grp not in COMMON_GROUPS:
                grp = infer_common_group(target)
            self.common_items.append([grp, str(target), str(abbr)])
        self._rebuild_grid()

    def _sync_from_entries(self):
        self.common_items = [
            [grp, t_ent.get().strip(), a_ent.get().strip()]
            for grp, t_ent, a_ent in self.common_entries
        ]

    def _rebuild_grid(self):
        for w in self.groups_frame.winfo_children():
            w.destroy()
        self.common_entries = []

        grouped = {g: [] for g in COMMON_GROUPS}
        for idx_all, (grp, target, abbr) in enumerate(self.common_items):
            grouped[grp].append((idx_all, target, abbr))

        for grp in COMMON_GROUPS:
            box = ttk.LabelFrame(self.groups_frame, text=grp, padding=6)
            box.pack(fill="x", pady=4)

            items = grouped[grp]
            if not items:
                ttk.Label(box, text="（無項目）", foreground="#999999").pack(anchor="w", padx=4)
                continue

            grid = ttk.Frame(box)
            grid.pack(fill="x")
            cols = 3 if grp in ("六轉技能", "HEXA屬性") else 4
            for idx, (idx_all, target, abbr) in enumerate(items):
                r, c = divmod(idx, cols)
                grid.columnconfigure(c, weight=1)
                cell = ttk.Frame(grid)
                cell.grid(row=r, column=c, sticky="ew", padx=5, pady=4)

                t_ent = ttk.Entry(cell, font=("Consolas", 9), width=10)
                t_ent.insert(0, target)
                t_ent.pack(side="left", fill="x", expand=True)

                ttk.Label(cell, text="➜").pack(side="left", padx=2)

                a_ent = ttk.Entry(cell, font=("Microsoft JhengHei UI", 10), width=7)
                a_ent.insert(0, abbr)
                a_ent.pack(side="left", fill="x", expand=True)

                tk.Button(
                    cell, text="×", relief="flat", bd=0, fg="#999999", cursor="hand2",
                    font=("Arial", 9, "bold"),
                    command=lambda i=idx_all: self.remove_item(i),
                ).pack(side="left", padx=(2, 0))
                self.common_entries.append((grp, t_ent, a_ent))

    def add_item(self):
        self._sync_from_entries()
        grp = self.group_var.get()
        target = self.target_entry.get().strip()
        abbr = self.abbr_entry.get().strip()
        if not target or not abbr:
            messagebox.showwarning("欄位未填寫", "請同時輸入「圖檔名」與「簡稱」。")
            return
        self.common_items.append([grp, target, abbr])
        self.target_entry.delete(0, "end")
        self.abbr_entry.delete(0, "end")
        self._rebuild_grid()

    def remove_item(self, idx_all):
        self._sync_from_entries()
        if 0 <= idx_all < len(self.common_items):
            self.common_items.pop(idx_all)
            self._rebuild_grid()

    def save_mapping(self):
        self._sync_from_entries()
        new_cm = {}
        new_groups = {}
        for grp, target, abbr in self.common_items:
            if not abbr and not target:
                continue
            if not abbr or not target:
                messagebox.showwarning("欄位不完整", f"請確認「{grp}」中的圖檔名與簡稱皆已填寫。")
                return
            if abbr in new_cm:
                messagebox.showwarning("簡稱重複", f"簡稱 '{abbr}' 重複對應到多個圖檔，請修正後再儲存。")
                return
            new_cm[abbr] = target
            new_groups[abbr] = grp
        self.app.config_data["common_mapping"] = new_cm
        self.app.config_data["common_mapping_groups"] = new_groups
        core.save_config(self.app.config_data)
        self.app.log(f"[已儲存] 共用簡稱（共 {len(new_cm)} 筆）已更新至 {core.CONFIG_PATH}", "ok")
