import os
from tkinter import scrolledtext, ttk

import core


class SequenceTab(ttk.Frame):
    """強化順序分頁（編輯順序.txt 並即時標示格式與邏輯異常）。"""

    def __init__(self, parent, app):
        super().__init__(parent, padding=10)
        self.app = app
        self._build_ui()

    def _build_ui(self):
        self.status_label = ttk.Label(self, text="", foreground="#555555")
        self.status_label.pack(anchor="w", pady=(0, 4))

        self.seq_text = scrolledtext.ScrolledText(
            self, height=8, font=("Microsoft JhengHei UI", 10), wrap="word"
        )
        self.seq_text.pack(fill="both", expand=True)
        self.seq_text.tag_configure("seq_err", background="#FFCDD2", foreground="#B71C1C")
        self.seq_text.tag_configure("seq_warn", background="#FFE0B2", foreground="#E65100")
        self.seq_text.bind("<KeyRelease>", lambda _e: self.highlight_issues())

        btn_row = ttk.Frame(self)
        btn_row.pack(fill="x", pady=(8, 0))
        self.save_btn = ttk.Button(btn_row, text="儲存強化順序", command=self.save_sequence)
        self.save_btn.pack(side="right")

    def set_global_mode(self):
        self.seq_text.configure(state="normal")
        self.seq_text.delete("1.0", "end")
        self.seq_text.insert("1.0", "請先在上方選擇單一職業以檢視或編輯順序.txt。")
        self.seq_text.configure(state="disabled")
        self.status_label.configure(text="", foreground="#555555")
        self.save_btn.configure(state="disabled")

    def load_character(self, char):
        seq_path = os.path.join(core.TARGET_DIR, char, "順序.txt")
        self.seq_text.configure(state="normal")
        self.seq_text.delete("1.0", "end")
        if os.path.exists(seq_path):
            try:
                with open(seq_path, "r", encoding="utf-8") as f:
                    self.seq_text.insert("1.0", f.read())
            except Exception as e:
                self.app.log(f"[{char}] 讀取 順序.txt 失敗：{e}", "err")
        self.save_btn.configure(state="normal")
        self.highlight_issues()

    def save_sequence(self):
        if self.app.is_global_selected():
            return
        char = self.app.target_var.get()
        seq_path = os.path.join(core.TARGET_DIR, char, "順序.txt")
        content = self.seq_text.get("1.0", "end-1c")
        with open(seq_path, "w", encoding="utf-8") as f:
            f.write(content)
        self.app.log(f"[已儲存] {char} 的強化順序已寫入 {seq_path}", "ok")

    def highlight_issues(self):
        self.seq_text.tag_remove("seq_err", "1.0", "end")
        self.seq_text.tag_remove("seq_warn", "1.0", "end")
        if self.app.is_global_selected():
            self.status_label.configure(text="", foreground="#555555")
            return

        merged_mapping = dict(self.app.config_data.get("common_mapping", {}))
        merged_mapping.update(self.app.mapping_tab.get_live_mapping())

        raw_text = self.seq_text.get("1.0", "end-1c")
        lines = raw_text.split("\n")
        non_empty_indices = [idx for idx, ln in enumerate(lines) if ln.strip()]

        err_count = 0
        warn_count = 0
        prev_skill = None
        last_seen = {}

        for seq_pos in range(1, len(non_empty_indices), 2):
            line_idx = non_empty_indices[seq_pos]
            line_no = line_idx + 1
            line_str = lines[line_idx]

            col = 0
            for part in line_str.split("➜"):
                stripped = part.strip()
                if stripped:
                    lead_spaces = len(part) - len(part.lstrip())
                    start_col = col + lead_spaces
                    end_col = start_col + len(stripped)
                    start_idx = f"{line_no}.{start_col}"
                    end_idx = f"{line_no}.{end_col}"

                    m = core.SKILL_LEVEL_RE.match(stripped)
                    if not m:
                        self.seq_text.tag_add("seq_err", start_idx, end_idx)
                        err_count += 1
                    else:
                        skill, level_str = m.group(1), m.group(2)
                        if skill == "屬性":
                            skill_key = f"HEXA{level_str}"
                            lv = 20
                        elif skill in merged_mapping:
                            skill_key = merged_mapping[skill]
                            lv = int(level_str)
                        else:
                            self.seq_text.tag_add("seq_err", start_idx, end_idx)
                            err_count += 1
                            col += len(part) + 1
                            continue

                        has_warn = (prev_skill == skill_key) or (
                            skill_key in last_seen
                            and (skill_key.startswith("HEXA") or lv <= last_seen[skill_key][0])
                        )
                        if has_warn:
                            self.seq_text.tag_add("seq_warn", start_idx, end_idx)
                            warn_count += 1

                        prev_skill = skill_key
                        last_seen[skill_key] = (lv, start_idx, end_idx, has_warn)

                col += len(part) + 1

        for skill_key, (lv, start_idx, end_idx, already_warned) in last_seen.items():
            if not skill_key.startswith("HEXA") and lv != 30:
                if not already_warned:
                    self.seq_text.tag_add("seq_warn", start_idx, end_idx)
                    warn_count += 1

        if err_count == 0 and warn_count == 0:
            self.status_label.configure(text="✓ 順序檢查正常，未發現問題", foreground="#1B7A3E")
        else:
            parts = []
            if err_count:
                parts.append(f"紅底（簡稱/格式錯誤）{err_count} 處")
            if warn_count:
                parts.append(f"橘底（連續相同/等級異常/未達30等）{warn_count} 處")
            self.status_label.configure(
                text="⚠ 偵測到問題：" + "、".join(parts),
                foreground="#C62828" if err_count else "#D97706",
            )
