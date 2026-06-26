"""設定の読み書き (~/.config/harihari/settings.json)."""

import json
import os
from pathlib import Path

CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "harihari"


def ensure_private_dir():
    """設定ディレクトリを本人のみアクセス可(0700)で用意する。"""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(CONFIG_DIR, 0o700)
    except OSError:
        pass


def write_private(path, text):
    """ファイルを本人のみ読み書き可(0600)で原子的に書き出す。"""
    ensure_private_dir()
    tmp = Path(path).with_suffix(".tmp")
    # 先に 0600 で作成してから書く(他者に一瞬でも見えないように)
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(str(tmp), str(path))
    try:
        os.chmod(str(path), 0o600)
    except OSError:
        pass
SETTINGS_FILE = CONFIG_DIR / "settings.json"
HISTORY_FILE = CONFIG_DIR / "history.json"

DEFAULTS = {
    # 二回タップ判定: 1回目の離上から 2回目の離上までの許容間隔(秒)
    "double_tap_interval": 0.40,
    # 1回の「タップ」として認める押下→離上の最大保持時間(秒)
    "tap_max_duration": 0.30,
    # トリガキー: "ctrl" または "super"
    "hotkey": "ctrl",
    # 選択後に自動で Ctrl+V を送って貼り付けるか
    "auto_paste": True,
    # 貼り付け送出までの遅延(ms) — ウィンドウを隠して元アプリにフォーカスが戻る時間
    "paste_delay_ms": 130,
    # 履歴の最大保持件数(ピン留めは別枠で常に保持)
    "max_items": 200,
    # パスワードマネージャ等が「秘密」と印を付けたコピーは履歴に残さない
    "skip_secret": True,
    # クリップボード監視のポーリング間隔(ms)
    "poll_ms": 500,
    # ウィンドウサイズ
    "window_width": 580,
    "window_height": 440,
}


def load_config():
    cfg = dict(DEFAULTS)
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            user = json.load(f)
        if isinstance(user, dict):
            cfg.update({k: v for k, v in user.items() if k in DEFAULTS})
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        # 初回はデフォルトを書き出しておく
        save_config(cfg)
    return cfg


def save_config(cfg):
    write_private(SETTINGS_FILE, json.dumps(cfg, ensure_ascii=False, indent=2))
