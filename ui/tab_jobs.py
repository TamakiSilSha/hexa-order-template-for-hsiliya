import json
import os
import tkinter as tk
from tkinter import messagebox, ttk

import core


class JobsTab(ttk.Frame):
    """職業群管理分頁（五大職業群拖曳排序與一鍵新增職業）。"""

    def __init__(self, parent, app):
        super().__init__(parent, padding=10)
        self.app = app
        self._drag_item = None
        self.group_nodes = {}
        self._build_ui()

    def _build_ui(self):
        ttk.Label(
            self,
            text="按住職業名稱可上下拖曳調整順序（也可跨職業群拖曳），新增職業會自動建立對應資料夾與範本：",
            foreground="#555555",
        ).pack(anchor="w", pady=(0, 6))

        tree_wrap = ttk.Frame(self)
        tree_wrap.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(tree_wrap, columns=("status",), show="tree headings", height=8)
        self.tree.heading("#0", text="職業群 / 職業名稱")
        self.tree.heading("status", text="資料夾狀態")
        self.tree.column("#0", width=260, anchor="w")
        self.tree.column("status", width=160, anchor="center")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<ButtonPress-1>", self._on_drag_start)
        self.tree.bind("<B1-Motion>", self._on_drag_motion)
        self.tree.bind("<ButtonRelease-1>", self._on_drag_end)

        scroll = ttk.Scrollbar(tree_wrap, orient="vertical", command=self.tree.yview)
        scroll.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scroll.set)

        edit_row = ttk.Frame(self)
        edit_row.pack(fill="x", pady=(8, 0))

        ttk.Label(edit_row, text="職業群：").pack(side="left")
        self.group_var = tk.StringVar(value="劍士")
        self.group_combo = ttk.Combobox(
            edit_row, textvariable=self.group_var,
            values=["劍士", "法師", "弓箭手", "盜賊", "海盜"], state="readonly", width=9,
        )
        self.group_combo.pack(side="left", padx=(2, 8))

        ttk.Label(edit_row, text="新職業名稱：").pack(side="left")
        self.add_entry = ttk.Entry(edit_row, width=14, font=("Microsoft JhengHei UI", 10))
        self.add_entry.pack(side="left", padx=(2, 6))

        ttk.Button(edit_row, text="新增職業", command=self.add_job).pack(side="left", padx=(0, 6))
        ttk.Button(edit_row, text="移出清單", command=self.remove_job).pack(side="left")
        ttk.Button(edit_row, text="儲存職業群順序", command=self.save_groups).pack(side="right")

    def load_from_config(self, config_data):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.group_nodes = {}
        default_groups = ["劍士", "法師", "弓箭手", "盜賊", "海盜"]
        job_groups = config_data.get("job_groups", {})
        if not isinstance(job_groups, dict) or not job_groups:
            job_groups = {g: [] for g in default_groups}

        group_names = list(job_groups.keys())
        self.group_combo["values"] = group_names
        if self.group_var.get() not in group_names:
            self.group_var.set(group_names[0])

        seen = set()
        for grp_name, members in job_groups.items():
            node = self.tree.insert("", "end", text=grp_name, open=True)
            self.group_nodes[grp_name] = node
            if not isinstance(members, list):
                continue
            for name in members:
                if name in seen:
                    continue
                seen.add(name)
                exists = os.path.isdir(os.path.join(core.TARGET_DIR, name))
                st = "正常" if exists else "缺少資料夾"
                self.tree.insert(node, "end", text=name, values=(st,))

    def _on_drag_start(self, event):
        item = self.tree.identify_row(event.y)
        self._drag_item = item if (item and self.tree.parent(item)) else None

    def _on_drag_motion(self, event):
        if not self._drag_item:
            return
        target = self.tree.identify_row(event.y)
        if not target or target == self._drag_item:
            return
        target_parent = self.tree.parent(target)
        if not target_parent:
            self.tree.move(self._drag_item, target, 0)
        else:
            self.tree.move(self._drag_item, target_parent, self.tree.index(target))

    def _on_drag_end(self, _event):
        self._drag_item = None

    def add_job(self):
        grp = self.group_var.get()
        name = self.add_entry.get().strip()
        if not name:
            messagebox.showwarning("欄位未填寫", "請輸入新職業名稱。")
            return
        for g_node in self.group_nodes.values():
            for item in self.tree.get_children(g_node):
                if self.tree.item(item, "text") == name:
                    messagebox.showinfo("已存在", f"「{name}」已經在職業群清單中了。")
                    return

        char_dir = os.path.join(core.TARGET_DIR, name)
        os.makedirs(char_dir, exist_ok=True)
        mp = os.path.join(char_dir, "mapping.json")
        if not os.path.exists(mp):
            with open(mp, "w", encoding="utf-8") as f:
                json.dump({}, f, ensure_ascii=False, indent=4)
        sp = os.path.join(char_dir, "順序.txt")
        if not os.path.exists(sp):
            with open(sp, "w", encoding="utf-8") as f:
                f.write("加成最高：\n\n加成次高：\n\n加成三高：\n\n加成後段：\n")

        self.tree.insert(self.group_nodes[grp], "end", text=name, values=("正常",))
        self.add_entry.delete(0, "end")
        self.save_groups()
        self.app.log(f"[已新增] 職業「{name}」已加入「{grp}」並建立資料夾 {char_dir}", "ok")

    def remove_job(self):
        for item in self.tree.selection():
            if self.tree.parent(item):
                self.tree.delete(item)

    def save_groups(self):
        new_groups = {
            grp: [self.tree.item(item, "text") for item in self.tree.get_children(g_node)]
            for grp, g_node in self.group_nodes.items()
        }
        self.app.config_data["job_groups"] = new_groups
        core.save_config(self.app.config_data)
        self.app.log(f"[已儲存] 職業群順序已更新至 {core.CONFIG_PATH}", "ok")
        self.app.reload_all()
