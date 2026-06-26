#!/usr/bin/env bash
# Harihari アンインストーラ
set -euo pipefail

echo "==> 常駐プロセスを停止"
harihari --quit 2>/dev/null || true

echo "==> 自動起動エントリを削除"
rm -f "$HOME/.config/autostart/harihari.desktop"

echo "==> Python パッケージを削除"
python3 -m pip uninstall -y harihari || true

echo "完了。設定/履歴を消す場合は:  rm -rf ~/.config/harihari"
