#!/usr/bin/env bash
# GNOME(Wayland/X11) のカスタムショートカットに `harihari --toggle` を登録する。
# Wayland では Ctrl 二回連打が使えないため、この単発キーで呼び出す。
#
# 使い方:
#   ./setup-shortcut.sh                 # 既定 <Super>v に割当て
#   ./setup-shortcut.sh '<Super>c'      # 任意のキーに割当て
#   ./setup-shortcut.sh --remove        # 登録を解除
set -euo pipefail

SCHEMA="org.gnome.settings-daemon.plugins.media-keys"
KEYPATH="/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/harihari/"
BINDING="${1:-<Super>v}"

if ! command -v gsettings >/dev/null; then
  echo "gsettings が見つかりません(GNOME 以外?)。手動でショートカットを設定してください。" >&2
  exit 1
fi

# 現在のリストを取得し、harihari のパスを追加/削除して書き戻す(重複防止)
update_list() {
  local mode="$1"  # add | remove
  python3 - "$mode" "$KEYPATH" <<'PY'
import subprocess, sys, ast
mode, path = sys.argv[1], sys.argv[2]
schema = "org.gnome.settings-daemon.plugins.media-keys"
cur = subprocess.check_output(["gsettings","get",schema,"custom-keybindings"]).decode().strip()
try:
    lst = ast.literal_eval(cur) if cur not in ("@as []","") else []
except Exception:
    lst = []
lst = [x for x in lst if x != path]
if mode == "add":
    lst.append(path)
val = "[" + ", ".join("'%s'" % x for x in lst) + "]"
subprocess.check_call(["gsettings","set",schema,"custom-keybindings",val])
PY
}

if [ "$BINDING" = "--remove" ]; then
  update_list remove
  echo "Harihari のショートカット登録を解除しました。"
  exit 0
fi

update_list add
SUB="${SCHEMA}.custom-keybinding:${KEYPATH}"
gsettings set "$SUB" name 'Harihari'
gsettings set "$SUB" command 'harihari --toggle'
gsettings set "$SUB" binding "$BINDING"

echo "登録しました: $BINDING → harihari --toggle"
echo "  (確認: 設定 → キーボード → キーボードショートカット → カスタム)"
echo "  harihari が常駐していれば、そのキーで検索ボックスが開きます。"
echo "  解除:  ./setup-shortcut.sh --remove"
