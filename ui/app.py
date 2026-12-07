import json
import os
import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk

import core
from .tab_colors import GlowColorTab, PriorityColorTab
from .tab_common import CommonMappingTab
from .tab_jobs import JobsTab
from .tab_layout import LayoutTab
from .tab_mapping import MappingTab
from .tab_sequence import SequenceTab
from .utils import GLOBAL_OPTION, normalize_color_to_hex


class EnhanceOrderGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("強化順序模板工具")
        self.geometry("1060x780")
        self.minsize(900, 680)

        self.config_data = {}
        self.characters = []
        self.char_to_group = {}
        self.last_valid_target = GLOBAL_OPTION
        self.tab_frames = {}
        self.tab_buttons = {}
        self.active_tab = None
        self.is_busy = False

        self._build_ui()
        self.reload_all()

    def _build_ui(self):
        # 1. 頂部：職業選擇列
        top_frame = ttk.Frame(self)
        top_frame.pack(fill="x", padx=10, pady=6)

        ttk.Label(top_frame, text="選擇對象：", font=("Microsoft JhengHei UI", 10, "bold")).pack(side="left")
        self.target_var = tk.StringVar(value=GLOBAL_OPTION)
        self.target_combo = ttk.Combobox(
            top_frame, textvariable=self.target_var, state="readonly", width=28,
            font=("Microsoft JhengHei UI", 10),
        )
        self.target_combo.pack(side="left", padx=(4, 8))
        self.target_combo.bind("<<ComboboxSelected>>", lambda _e: self.on_target_changed())

        ttk.Button(top_frame, text="重新整理清單", command=self.reload_all).pack(side="left")

        self.status_label = ttk.Label(top_frame, text="", foreground="#555555")
        self.status_label.pack(side="right")

        # 2. 上下可拖曳調整佔比的分割視窗
        self.main_pane = ttk.PanedWindow(self, orient="vertical")
        self.main_pane.pack(fill="both", expand=True, padx=10, pady=(4, 10))

        # 上半部：分頁區（1~3 置左，4~7 置右）
        tabs_container = ttk.Frame(self.main_pane)
        self.main_pane.add(tabs_container, weight=3)

        tab_bar = ttk.Frame(tabs_container)
        tab_bar.pack(fill="x")

        self.tab_content = ttk.Frame(tabs_container, relief="groove", borderwidth=1)
        self.tab_content.pack(fill="both", expand=True)
        self.tab_content.pack_propagate(False)

        self.mapping_tab = MappingTab(self.tab_content, self)
        self.seq_tab = SequenceTab(self.tab_content, self)
        self.layout_tab = LayoutTab(self.tab_content, self)
        self.color_tab = PriorityColorTab(self.tab_content, self)
        self.glow_tab = GlowColorTab(self.tab_content, self)
        self.common_tab = CommonMappingTab(self.tab_content, self)
        self.jobs_tab = JobsTab(self.tab_content, self)

        self.tab_frames = {
            "mapping": self.mapping_tab,
            "seq": self.seq_tab,
            "layout": self.layout_tab,
            "color": self.color_tab,
            "glow": self.glow_tab,
            "common": self.common_tab,
            "jobs": self.jobs_tab,
        }

        left_tabs = [
            ("mapping", "技能簡稱"),
            ("seq", "強化順序"),
            ("layout", "排版與預覽"),
        ]
        right_tabs = [
            ("jobs", "職業群"),
            ("common", "共用簡稱"),
            ("glow", "外光暈設定"),
            ("color", "優先度顏色"),
        ]
        for key, label in left_tabs:
            btn = tk.Button(
                tab_bar, text=label, relief="flat", bd=1, padx=12, pady=5,
                font=("Microsoft JhengHei UI", 9),
                command=lambda k=key: self.select_tab(k),
            )
            btn.pack(side="left", padx=(0, 2))
            self.tab_buttons[key] = btn
        for key, label in right_tabs:
            btn = tk.Button(
                tab_bar, text=label, relief="flat", bd=1, padx=12, pady=5,
                font=("Microsoft JhengHei UI", 9),
                command=lambda k=key: self.select_tab(k),
            )
            btn.pack(side="right", padx=(2, 0))
            self.tab_buttons[key] = btn

        self.select_tab("mapping")

        # 下半部：檢查與輸出操作列 + 執行結果區
        bottom_pane = ttk.Frame(self.main_pane)
        self.main_pane.add(bottom_pane, weight=1)

        action_frame = ttk.Frame(bottom_pane)
        action_frame.pack(fill="x", pady=(6, 6))

        self.check_one_btn = ttk.Button(
            action_frame, text="檢查目前職業", command=lambda: self.run_task("check_one")
        )
        self.check_one_btn.pack(side="left", padx=(0, 6))

        self.check_all_btn = ttk.Button(
            action_frame, text="檢查全部職業", command=lambda: self.run_task("check_all")
        )
        self.check_all_btn.pack(side="left", padx=(0, 14))

        self.gen_one_btn = ttk.Button(
            action_frame, text="產生目前職業圖片", command=lambda: self.run_task("gen_one")
        )
        self.gen_one_btn.pack(side="left", padx=(0, 6))

        self.gen_all_btn = ttk.Button(
            action_frame, text="產生全部職業圖片", command=lambda: self.run_task("gen_all")
        )
        self.gen_all_btn.pack(side="left")

        ttk.Button(action_frame, text="開啟結果資料夾", command=self.open_output_dir).pack(side="right")

        log_frame = ttk.LabelFrame(bottom_pane, text="檢查與執行結果", padding=8)
        log_frame.pack(fill="both", expand=True)

        self.log_text = scrolledtext.ScrolledText(
            log_frame, height=8, font=("Consolas", 10), state="disabled", wrap="word"
        )
        self.log_text.pack(fill="both", expand=True)
        self.log_text.tag_configure("ok", foreground="#1B7A3E")
        self.log_text.tag_configure("err", foreground="#C62828")
        self.log_text.tag_configure("info", foreground="#1565C0")
        self.log_text.tag_configure("warn", foreground="#D97706")

    def select_tab(self, key):
        if self.active_tab == key:
            return
        for k, frame in self.tab_frames.items():
            if k == key:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()
        for k, btn in self.tab_buttons.items():
            if k == key:
                btn.configure(
                    bg="#FFFFFF", fg="#1565C0", relief="solid",
                    font=("Microsoft JhengHei UI", 9, "bold"),
                )
            else:
                btn.configure(
                    bg="#E6E6E6", fg="#333333", relief="flat",
                    font=("Microsoft JhengHei UI", 9),
                )
        self.active_tab = key
        if key == "seq":
            self.seq_tab.highlight_issues()

    def log(self, message, tag=None, clear=False):
        self.log_text.configure(state="normal")
        if clear:
            self.log_text.delete("1.0", "end")
        if tag:
            self.log_text.insert("end", message + "\n", tag)
        else:
            self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def is_global_selected(self):
        return self.target_var.get() == GLOBAL_OPTION

    def reload_all(self):
        try:
            self.config_data = core.load_config()
        except Exception as e:
            messagebox.showerror("讀取設定失敗", str(e))
            return

        if os.path.isdir(core.TARGET_DIR):
            existing = {
                d for d in os.listdir(core.TARGET_DIR)
                if os.path.isdir(os.path.join(core.TARGET_DIR, d))
            }
            ordered, seen = [], set()
            self.char_to_group = {}
            job_groups = self.config_data.get("job_groups", {})
            if isinstance(job_groups, dict):
                for grp_name, members in job_groups.items():
                    if not isinstance(members, list):
                        continue
                    for name in members:
                        if name in existing and name not in seen:
                            ordered.append(name)
                            seen.add(name)
                            self.char_to_group[name] = grp_name
            for name in sorted(existing - seen):
                ordered.append(name)
                self.char_to_group[name] = "未分類"
            self.characters = ordered
        else:
            self.characters = []
            self.char_to_group = {}

        options = [GLOBAL_OPTION]
        job_groups = self.config_data.get("job_groups", {})
        if isinstance(job_groups, dict) and job_groups:
            shown = set()
            for grp_name, members in job_groups.items():
                grp_members = [m for m in members if m in self.characters and m not in shown]
                if grp_members:
                    options.append(f"── {grp_name} ──")
                    options.extend(grp_members)
                    shown.update(grp_members)
            others = [c for c in self.characters if c not in shown]
            if others:
                options.append("── 未分類 ──")
                options.extend(others)
        else:
            options.extend(self.characters)

        self.target_combo["values"] = options
        if self.target_var.get() not in options or self.target_var.get().startswith("── "):
            self.target_var.set(GLOBAL_OPTION)
        self.last_valid_target = self.target_var.get()

        self.status_label.configure(text=f"共 {len(self.characters)} 個職業")
        self.layout_tab.load_layout(core.get_layout(self.config_data))
        self.glow_tab.load_from_config(self.config_data)
        self.common_tab.load_from_config(self.config_data)
        self.jobs_tab.load_from_config(self.config_data)
        self.on_target_changed()

    def on_target_changed(self):
        if self.target_var.get().startswith("── "):
            self.target_var.set(self.last_valid_target)
            return
        self.last_valid_target = self.target_var.get()

        default_colors = [
            normalize_color_to_hex(c) for c in self.config_data.get("colors", [])
        ]

        if self.is_global_selected():
            self.status_label.configure(text=f"共 {len(self.characters)} 個職業")
            self.color_tab.load_global(default_colors)
            self.mapping_tab.set_global_mode()
            self.seq_tab.set_global_mode()
            self.check_one_btn.configure(state="disabled")
            self.gen_one_btn.configure(state="disabled")
            return

        char = self.target_var.get()
        grp = self.char_to_group.get(char, "")
        grp_suffix = f"（{grp}）" if grp else ""
        self.status_label.configure(text=f"目前職業：{char}{grp_suffix} ｜ 共 {len(self.characters)} 個職業")

        mapping_path = os.path.join(core.TARGET_DIR, char, "mapping.json")
        char_mapping = {}
        if os.path.exists(mapping_path):
            try:
                with open(mapping_path, "r", encoding="utf-8") as f:
                    char_mapping = json.load(f)
            except Exception as e:
                self.log(f"[{char}] 讀取 mapping.json 失敗：{e}", "err")

        self.color_tab.load_character(char, char_mapping, default_colors)
        self.mapping_tab.load_character(char, char_mapping)
        self.seq_tab.load_character(char)
        self.check_one_btn.configure(state="normal")
        self.gen_one_btn.configure(state="normal")

    def _set_busy(self, busy):
        self.is_busy = busy
        state = "disabled" if busy else "normal"
        self.check_all_btn.configure(state=state)
        self.gen_all_btn.configure(state=state)
        if not self.is_global_selected():
            self.check_one_btn.configure(state=state)
            self.gen_one_btn.configure(state=state)

    def run_task(self, mode):
        if self.is_busy:
            return
        if mode in ("check_one", "gen_one") and self.is_global_selected():
            messagebox.showinfo("提示", "請先在上方下拉選單選擇一個職業。")
            return

        targets = [self.target_var.get()] if mode in ("check_one", "gen_one") else list(self.characters)
        do_render = mode in ("gen_one", "gen_all")

        self._set_busy(True)
        action_name = "產生圖片" if do_render else "檢查"
        self.log(f"開始{action_name}（共 {len(targets)} 個職業）...", "info", clear=True)

        def worker():
            try:
                config = core.load_config()
                layout = core.get_layout(config)
                glow_rules = core.get_glow_rules(config)
                arrow_img, font = core.load_shared_resources(layout["FONT_SIZE"])
                if do_render:
                    os.makedirs(core.OUTPUT_DIR, exist_ok=True)
            except Exception as e:
                self.after(0, lambda: self._finish_task([], [("系統設定", [str(e)])], [], action_name))
                return

            succeeded, failed, warnings = [], [], []
            for char in targets:
                try:
                    if do_render:
                        all_seq, colors = core.get_sequence(char, config)
                        seq_keys = {skill_name for _, skill_name, _ in all_seq}
                        warns = core.check_sequence_logic(char, config) + core.check_glow_warnings(char, seq_keys)
                        if warns:
                            warnings.append((char, warns))
                        out_files = core.render_character(
                            char, all_seq, colors, arrow_img, font, layout, glow_rules=glow_rules
                        )
                        succeeded.append((char, len(out_files)))
                    else:
                        _, _, warns = core.validate_character(char, config)
                        if warns:
                            warnings.append((char, warns))
                        succeeded.append((char, 0))
                except core.CharacterError as e:
                    failed.append((char, e.errors))
                except Exception as e:
                    failed.append((char, [f"未預期錯誤：{e}"]))

            self.after(0, lambda: self._finish_task(succeeded, failed, warnings, action_name))

        threading.Thread(target=worker, daemon=True).start()

    def _finish_task(self, succeeded, failed, warnings, action_name):
        self._set_busy(False)
        if not failed:
            self.log(f"{action_name}完成：全部 {len(succeeded)} 個職業皆通過！", "ok")
        else:
            self.log(f"{action_name}完成：成功 {len(succeeded)} 個，失敗 {len(failed)} 個。", "err")
            self.log("\n=== 問題清單 ===", "err")
            for char, errs in failed:
                self.log(f"\n[{char}]", "err")
                for err in errs:
                    self.log(f"  - {err}", "err")
        if warnings:
            self.log("\n=== 順序邏輯與原圖提醒（不影響出圖）===", "warn")
            for char, warns in warnings:
                self.log(f"\n[{char}]", "warn")
                for w in warns:
                    self.log(f"  ! {w}", "warn")

    def open_output_dir(self):
        os.makedirs(core.OUTPUT_DIR, exist_ok=True)
        os.startfile(os.path.abspath(core.OUTPUT_DIR))
