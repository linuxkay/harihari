#!/usr/bin/env bash
# Harihari インストーラ (Ubuntu/Debian)
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

echo "==> 1/4 システム依存パッケージを導入 (sudo が必要)"
sudo apt-get update
sudo apt-get install -y \
    python3 python3-pip python3-gi gir1.2-gtk-3.0 \
    xdotool python3-setuptools

echo "==> 2/4 Python パッケージ(harihari 本体 + pynput)を --user で導入"
python3 -m pip install --user --upgrade .

# ~/.local/bin が PATH にあるか確認
BIN="$HOME/.local/bin"
case ":$PATH:" in
  *":$BIN:"*) : ;;
  *) echo "    注意: $BIN が PATH にありません。~/.bashrc に追記します。"
     echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc" ;;
esac

echo "==> 3/4 自動起動(ログイン時に常駐)を登録"
mkdir -p "$HOME/.config/autostart"
cp -f harihari.desktop "$HOME/.config/autostart/harihari.desktop"

echo "==> 4/4 セッション種別を確認"
if [ "${XDG_SESSION_TYPE:-}" = "wayland" ]; then
  cat <<'EOF'

  [!] 現在のセッションは Wayland です。
      Wayland ではセキュリティ上「Ctrl 二回タップ」のグローバル検知が
      動作しない場合があります。その場合は次で起動キーを割り当ててください:

      設定 → キーボード → キーボードショートカット → カスタムショートカット
        名前 : Harihari
        コマンド: harihari --toggle
        ショートカット: 例) Super+V

      ("Ctrl 二回タップ" を使いたい場合はログイン画面の歯車から
       "Ubuntu on Xorg" を選んでログインしてください)
EOF
fi

echo ""
echo "完了! 今すぐ起動するには新しい端末で:  harihari &"
echo "アンインストール:  ./uninstall.sh"
