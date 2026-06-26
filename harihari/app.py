"""アプリ本体 — 各コンポーネントを統合して常駐する."""

import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from .config import load_config
from .hotkey import DoubleTapListener
from .ipc import IPCServer
from .storage import Storage
from .ui import HarihariWindow

try:
    from pynput.keyboard import Controller, Key
    _KBD = Controller()
except Exception:  # pragma: no cover
    _KBD = None
    Key = None


class App:
    def __init__(self):
        self.config = load_config()
        self.storage = Storage(max_items=self.config["max_items"])
        self.window = HarihariWindow(
            self.storage,
            on_select=self.on_select,
            on_pin=self.storage.toggle_pin,
            on_delete=self.on_delete,
            on_clear=self.on_clear,
            width=self.config["window_width"],
            height=self.config["window_height"],
        )
        self.clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        self._last_clip = None
        self.ipc = IPCServer(self._handle_ipc)
        self.hotkey = DoubleTapListener(
            on_trigger=lambda: GLib.idle_add(self.window.show_window),
            hotkey=self.config["hotkey"],
            interval=self.config["double_tap_interval"],
            tap_max=self.config["tap_max_duration"],
        )

    # ---- 単一起動 -------------------------------------------------
    def acquire(self):
        if not self.ipc.bind():
            return False
        self.ipc.start()
        return True

    def _handle_ipc(self, cmd):
        if cmd == "toggle":
            GLib.idle_add(self.window.toggle_window)
        elif cmd == "show":
            GLib.idle_add(self.window.show_window)
        elif cmd == "hide":
            GLib.idle_add(self.window.hide_window)
        elif cmd == "quit":
            GLib.idle_add(self.quit)

    # ---- クリップボード監視 --------------------------------------
    def _is_secret(self):
        """パスワードマネージャ等が「秘密」と印を付けたコピーか判定。"""
        ok, targets = self.clipboard.wait_for_targets()
        if not ok or not targets:
            return False
        names = {t.name() for t in targets if t is not None}
        # KeePassXC 等が付与する慣習的なヒント
        return bool(names & {"x-kde-passwordManagerHint", "x-kde-passwordManagerHint\x00"})

    def _clear_system_clipboard(self):
        """システムのクリップボードを空にし、再登録されないようにする。"""
        self.clipboard.set_text("", -1)
        self._last_clip = ""

    def on_delete(self, text):
        """履歴から1件削除。現在のクリップボード値と同じなら本体も空にする。"""
        self.storage.remove(text)
        if self.clipboard.wait_for_text() == text:
            self._clear_system_clipboard()

    def on_clear(self, keep_pinned):
        """履歴を全消去。現在のクリップボード値が消えたなら本体も空にする。"""
        self.storage.clear(keep_pinned=keep_pinned)
        cur = self.clipboard.wait_for_text()
        if cur and not any(i["text"] == cur for i in self.storage.items):
            self._clear_system_clipboard()

    def _poll_clipboard(self):
        if self.config["skip_secret"] and self._is_secret():
            return True  # 秘密コピーは履歴に残さない
        text = self.clipboard.wait_for_text()
        if text is not None and text != self._last_clip:
            self._last_clip = text
            if self.storage.add(text) and self.window.get_visible():
                self.window.refresh()
        return True  # 継続

    # ---- 選択 → 貼り付け -----------------------------------------
    def on_select(self, text):
        self._last_clip = text
        self.clipboard.set_text(text, -1)
        self.clipboard.store()
        self.storage.add(text)
        if self.config["auto_paste"] and _KBD is not None:
            GLib.timeout_add(self.config["paste_delay_ms"], self._send_paste)

    def _send_paste(self):
        try:
            _KBD.press(Key.ctrl)
            _KBD.press("v")
            _KBD.release("v")
            _KBD.release(Key.ctrl)
        except Exception:
            pass
        return False

    # ---- 起動 / 終了 ----------------------------------------------
    def run(self):
        GLib.timeout_add(self.config["poll_ms"], self._poll_clipboard)
        if self.hotkey.available:
            self.hotkey.start()
            mode = f"{self.config['hotkey'].upper()} 二回タップで起動"
        else:
            mode = "pynput 不在 — `harihari --toggle` をショートカットに割当ててください"
        print(f"[Harihari] 常駐開始 ({mode}) / Ctrl+C で終了")
        try:
            Gtk.main()
        except KeyboardInterrupt:
            pass
        finally:
            self.quit()

    def quit(self):
        self.hotkey.stop()
        self.ipc.stop()
        try:
            Gtk.main_quit()
        except Exception:
            pass
        sys.exit(0)
