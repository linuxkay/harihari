# Harihari（貼り貼り）

修飾キーを **二回タップ** すると **検索ボックス付き** のクリップボード履歴ウィンドウが
立ち上がる、Linux 向けクリップボードマネージャです。
（Windows の Clibor の操作感に着想を得ています）

<p align="center">
  <img src="docs/harihari.png" alt="Harihari のスクリーンショット" width="500">
</p>

## 特長
- ⌨️ **Ctrl 二回タップで起動**（X11 セッション）
- 🔍 **検索ボックス** … 入力するだけで履歴を絞り込み
- ↑↓ で選択 / **Enter で貼り付け**（自動 Ctrl+V）/ Esc で閉じる
- 📌 **ピン留め**（Ctrl+P）/ 🗑 削除（Del）/ 重複排除 / 履歴上限
- 💾 履歴は `~/.config/harihari/history.json` に保存
- 🧩 Wayland 用フォールバック … `harihari --toggle` をショートカットに割当て

## インストール（Ubuntu / Debian）

### 方法A: .deb パッケージ（推奨・pip 不要）
```bash
cd harihari
chmod +x build-deb.sh
./build-deb.sh
sudo apt install ./dist/harihari_0.1.0_all.deb   # 依存も自動導入
```
- 依存（`python3-gi` `gir1.2-gtk-3.0` `python3-pynput` `xdotool`）は apt が自動解決
- 削除は `sudo apt remove harihari`
- ※ `.deb` のビルドには `dpkg-deb`（`dpkg-dev`）が必要です

### 方法B: スクリプト導入（pip --user）
```bash
cd harihari
chmod +x install.sh uninstall.sh
./install.sh
```
`install.sh` が行うこと:
1. `python3-gi gir1.2-gtk-3.0 xdotool` 等を apt で導入
2. 本体と `pynput` を `pip install --user` で導入（`harihari` コマンドが入る）
3. ログイン時の自動起動を登録（`~/.config/autostart`）

導入後すぐ使うには:
```bash
harihari &
```

## 使い方
| 操作 | 動作 |
|------|------|
| **Ctrl を二回タップ** | ウィンドウ表示（X11） |
| 文字入力 | 履歴を検索（絞り込み） |
| ↑ / ↓ | 候補を移動 |
| **Enter** | 選択項目をコピーして貼り付け |
| Ctrl+P | 選択項目のピン留め切替 |
| Del | 選択項目を履歴から削除 |
| Esc / フォーカス外し | ウィンドウを閉じる |

CLI:
```bash
harihari            # 常駐起動（多重起動時は表示のみ）
harihari --toggle   # 表示/非表示を切替（ショートカット割当て用）
harihari --show     # 表示
harihari --quit     # 常駐を終了
```

## Wayland について
Ubuntu 22.04 以降の標準は **Wayland** で、セキュリティ上グローバルキー監視
（Ctrl 二回タップ）が動作しないことがあります。その場合は:

- **設定 → キーボード → キーボードショートカット → カスタム** で
  コマンド `harihari --toggle` に好きなキー（例: `Super+V`）を割り当てる、または
- ログイン画面の歯車から **「Ubuntu on Xorg」** を選んでログインする
  （こうすれば Ctrl 二回タップがそのまま使えます）

検索・履歴・貼り付け機能自体はどちらのセッションでも動作します。

## 設定
`~/.config/harihari/settings.json`（初回起動時に自動生成）:
```json
{
  "double_tap_interval": 0.40,   // 二回タップの許容間隔(秒)
  "tap_max_duration": 0.30,      // 1タップの最大保持時間(秒)
  "hotkey": "ctrl",              // "ctrl" または "super"
  "auto_paste": true,            // 選択後に自動で Ctrl+V
  "paste_delay_ms": 130,
  "max_items": 200,              // 履歴の上限(ピン留めは別枠)
  "poll_ms": 500
}
```

## アンインストール
```bash
./uninstall.sh
# 設定/履歴も消すなら:
rm -rf ~/.config/harihari
```

## 構成
```
harihari/
├── harihari/
│   ├── main.py        # CLI / エントリポイント
│   ├── app.py         # 統合・常駐・クリップボード監視・貼り付け
│   ├── ui.py          # GTK3 検索ウィンドウ
│   ├── hotkey.py      # Ctrl/Super 二回タップ検知 (pynput)
│   ├── ipc.py         # Unix ソケット(単一起動 & 外部トリガ)
│   ├── storage.py     # 履歴の永続化
│   └── config.py      # 設定
├── install.sh / uninstall.sh
├── harihari.desktop    # 自動起動
└── pyproject.toml
```

## ライセンス
MIT
