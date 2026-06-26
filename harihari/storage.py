"""クリップボード履歴の永続化."""

import json
import time

from .config import HISTORY_FILE, write_private


class Storage:
    def __init__(self, max_items=200):
        self.max_items = max_items
        # 各要素: {"text": str, "ts": float, "pinned": bool}
        self.items = []
        self.load()

    def load(self):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                self.items = [i for i in data if isinstance(i, dict) and "text" in i]
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            self.items = []

    def save(self):
        write_private(HISTORY_FILE, json.dumps(self.items, ensure_ascii=False, indent=2))

    def add(self, text):
        """履歴に追加(重複は先頭へ移動)。追加されたら True."""
        if not text or not text.strip():
            return False
        existing = next((i for i in self.items if i["text"] == text), None)
        pinned = bool(existing["pinned"]) if existing else False
        self.items = [i for i in self.items if i["text"] != text]
        self.items.insert(0, {"text": text, "ts": time.time(), "pinned": pinned})
        self._trim()
        self.save()
        return True

    def remove(self, text):
        before = len(self.items)
        self.items = [i for i in self.items if i["text"] != text]
        if len(self.items) != before:
            self.save()

    def toggle_pin(self, text):
        for i in self.items:
            if i["text"] == text:
                i["pinned"] = not i.get("pinned", False)
                self.save()
                return i["pinned"]
        return False

    def clear(self, keep_pinned=True):
        self.items = [i for i in self.items if i.get("pinned")] if keep_pinned else []
        self.save()

    def _trim(self):
        while len(self.items) > self.max_items:
            # 末尾(最古)から、ピン留めでない要素を削除
            idx = next(
                (k for k in range(len(self.items) - 1, -1, -1)
                 if not self.items[k].get("pinned")),
                None,
            )
            if idx is None:
                break
            self.items.pop(idx)

    def query(self, text):
        """検索文字列でフィルタ。ピン留め優先、新しい順。"""
        text = (text or "").strip().lower()
        if text:
            res = [i for i in self.items if text in i["text"].lower()]
        else:
            res = list(self.items)
        res.sort(key=lambda i: (not i.get("pinned"), -i.get("ts", 0)))
        return res
