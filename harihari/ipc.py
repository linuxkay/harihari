"""Unix ドメインソケットによる単一起動制御 & 外部トリガ.

  - 本体は SOCKET_PATH を bind して常駐する(単一起動ロック)。
  - `harihari --toggle` 等は send_command() で本体にコマンドを送る。
"""

import os
import socket
import threading
from pathlib import Path

_RUNTIME = os.environ.get("XDG_RUNTIME_DIR") or f"/tmp/harihari-{os.getuid()}"
SOCKET_PATH = Path(_RUNTIME) / "harihari.sock"


def send_command(cmd, timeout=1.0):
    """本体へコマンド送信。成功(本体が生きている)なら True。"""
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(timeout)
        s.connect(str(SOCKET_PATH))
        s.sendall(cmd.encode("utf-8"))
        s.close()
        return True
    except (FileNotFoundError, ConnectionRefusedError, OSError):
        return False


class IPCServer(threading.Thread):
    """受信したコマンド文字列を handler(cmd) に渡す常駐スレッド。"""

    def __init__(self, handler):
        super().__init__(daemon=True)
        self.handler = handler
        self._sock = None
        self._running = False

    def bind(self):
        """ソケットを確保。既に本体が生きていれば False(=多重起動)。"""
        Path(_RUNTIME).mkdir(parents=True, exist_ok=True)
        if SOCKET_PATH.exists():
            # 生きている本体があるか確認
            if send_command("ping"):
                return False
            try:
                SOCKET_PATH.unlink()  # 残骸ソケットを掃除
            except OSError:
                pass
        self._sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self._sock.bind(str(SOCKET_PATH))
        self._sock.listen(8)
        return True

    def run(self):
        self._running = True
        while self._running:
            try:
                conn, _ = self._sock.accept()
            except OSError:
                break
            try:
                data = conn.recv(4096).decode("utf-8").strip()
            except OSError:
                data = ""
            finally:
                conn.close()
            if data and data != "ping":
                try:
                    self.handler(data)
                except Exception:
                    pass

    def stop(self):
        self._running = False
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass
        try:
            SOCKET_PATH.unlink()
        except OSError:
            pass
