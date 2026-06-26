#!/usr/bin/env bash
# Harihari を .deb パッケージにビルドする。
#   依存(python3-gi, gir1.2-gtk-3.0, python3-pynput, xdotool)は
#   すべて apt 側で解決されるので pip は不要。
#
# 使い方:
#   ./build-deb.sh           # dist/harihari_<ver>_all.deb を生成
#   sudo apt install ./dist/harihari_<ver>_all.deb   # インストール
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

VERSION="0.1.0"
PKG="harihari"
ARCH="all"
BUILD="$HERE/build/${PKG}_${VERSION}_${ARCH}"
OUT="$HERE/dist"

echo "==> 1/4 旧ビルドを掃除"
rm -rf "$HERE/build" "$BUILD"
mkdir -p "$OUT"

echo "==> 2/4 ファイル配置"
# Python パッケージ本体
install -d "$BUILD/usr/lib/python3/dist-packages/harihari"
install -m 644 harihari/*.py "$BUILD/usr/lib/python3/dist-packages/harihari/"

# 実行ランチャ /usr/bin/harihari
install -d "$BUILD/usr/bin"
cat > "$BUILD/usr/bin/harihari" <<'EOF'
#!/usr/bin/python3
import sys
from harihari.main import main
sys.exit(main())
EOF
chmod 755 "$BUILD/usr/bin/harihari"

# デスクトップ起動エントリ
install -d "$BUILD/usr/share/applications"
install -m 644 harihari.desktop "$BUILD/usr/share/applications/harihari.desktop"

# ログイン時の自動起動(全ユーザ共通)
install -d "$BUILD/etc/xdg/autostart"
install -m 644 harihari.desktop "$BUILD/etc/xdg/autostart/harihari.desktop"

# ドキュメント
install -d "$BUILD/usr/share/doc/harihari"
install -m 644 README.md "$BUILD/usr/share/doc/harihari/README.md"

echo "==> 3/4 制御ファイル生成"
install -d "$BUILD/DEBIAN"
INSTALLED_KB=$(du -ks "$BUILD/usr" "$BUILD/etc" | awk '{s+=$1} END {print s}')
cat > "$BUILD/DEBIAN/control" <<EOF
Package: ${PKG}
Version: ${VERSION}
Section: utils
Priority: optional
Architecture: ${ARCH}
Depends: python3 (>= 3.8), python3-gi, gir1.2-gtk-3.0, python3-pynput, xdotool
Installed-Size: ${INSTALLED_KB}
Maintainer: Harihari <noreply@example.com>
Description: harihari — Linux クリップボードマネージャ
 Ctrl(または Super)キーを二回タップすると検索ボックス付きの
 クリップボード履歴ウィンドウが起動します。X11 セッションでは
 二回タップ、Wayland では 'harihari --toggle' をショートカットに
 割り当てて利用します。
EOF

# 任意の起動補助メッセージ
cat > "$BUILD/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
echo "Harihari をインストールしました。"
echo "  今すぐ起動:  harihari &"
echo "  Wayland の場合は 設定→キーボード で 'harihari --toggle' にキーを割当ててください。"
exit 0
EOF
chmod 755 "$BUILD/DEBIAN/postinst"

echo "==> 4/4 dpkg-deb でビルド"
DEB="$OUT/${PKG}_${VERSION}_${ARCH}.deb"
dpkg-deb --build --root-owner-group "$BUILD" "$DEB"

echo ""
echo "完成: $DEB"
echo "導入:  sudo apt install \"$DEB\"   (依存も自動導入)"
echo "削除:  sudo apt remove harihari"
