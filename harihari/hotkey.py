"""グローバルキー監視 — 修飾キーの「二回タップ」を検知する。

X11(Xorg) セッションで動作する。Wayland ではグローバルキー監視が
制限されるため、起動できない/反応しない場合がある(README 参照)。
"""

import time

try:
    from pynput import keyboard
    _PYNPUT_OK = True
except Exception:  # pragma: no cover - 環境により未導入
    keyboard = None
    _PYNPUT_OK = False


def _key_set(name):
    if not _PYNPUT_OK:
        return set()
    if name == "super":
        return {keyboard.Key.cmd, keyboard.Key.cmd_l, keyboard.Key.cmd_r}
    return {keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r}


class DoubleTapListener:
    """指定修飾キーを素早く2回タップすると on_trigger() を呼ぶ。

    「タップ」= 他キーを挟まずに短時間で押して離す動作。Ctrl+C のように
    他キーと併用した場合はカウントしない。
    """

    def __init__(self, on_trigger, hotkey="ctrl", interval=0.40, tap_max=0.30):
        self.on_trigger = on_trigger
        self.interval = interval
        self.tap_max = tap_max
        self._keys = _key_set(hotkey)
        self._press_time = None
        self._last_tap_time = 0.0
        self._other_pressed = False
        self._listener = None

    @property
    def available(self):
        return _PYNPUT_OK

    def _is_hotkey(self, key):
        return key in self._keys

    def on_press(self, key):
        if self._is_hotkey(key):
            if self._press_time is None:  # キーリピートで上書きしない
                self._press_time = time.time()
                self._other_pressed = False
        else:
            # 他キーが押されたらタップ列をキャンセル
            self._other_pressed = True
            self._last_tap_time = 0.0
            self._press_time = None

    def on_release(self, key):
        if not self._is_hotkey(key):
            return
        if self._press_time is None:
            return
        held = time.time() - self._press_time
        self._press_time = None
        if self._other_pressed or held > self.tap_max:
            self._last_tap_time = 0.0
            return
        now = time.time()
        if 0 < now - self._last_tap_time <= self.interval:
            self._last_tap_time = 0.0
            try:
                self.on_trigger()
            except Exception:
                pass
        else:
            self._last_tap_time = now

    def start(self):
        if not _PYNPUT_OK:
            return False
        self._listener = keyboard.Listener(
            on_press=self.on_press, on_release=self.on_release
        )
        self._listener.daemon = True
        self._listener.start()
        return True

    def stop(self):
        if self._listener:
            self._listener.stop()
            self._listener = None
