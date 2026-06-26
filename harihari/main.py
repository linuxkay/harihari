"""エントリポイント / CLI."""

import argparse
import sys

from . import __version__
from .ipc import send_command


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    parser = argparse.ArgumentParser(
        prog="harihari", description="harihari — Linux クリップボードマネージャ"
    )
    parser.add_argument("--toggle", action="store_true", help="表示/非表示を切替")
    parser.add_argument("--show", action="store_true", help="ウィンドウを表示")
    parser.add_argument("--hide", action="store_true", help="ウィンドウを隠す")
    parser.add_argument("--quit", action="store_true", help="常駐プロセスを終了")
    parser.add_argument("--version", action="version", version=f"harihari {__version__}")
    args = parser.parse_args(argv)

    # 外部コマンド: 常駐中の本体へ送る
    for flag in ("toggle", "show", "hide", "quit"):
        if getattr(args, flag):
            if send_command(flag):
                return 0
            if flag in ("hide", "quit"):
                print("常駐プロセスが見つかりません。", file=sys.stderr)
                return 1
            # 本体未起動なら、これから起動して表示する
            break

    # 本体を起動(GTK は遅延 import: --version 等を素早く返すため)
    from .app import App

    app = App()
    if not app.acquire():
        # 既に常駐済み → 表示だけして終了
        send_command("show")
        print("既に起動済みです。ウィンドウを表示しました。")
        return 0

    if args.show or args.toggle:
        from gi.repository import GLib
        GLib.idle_add(app.window.show_window)
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
