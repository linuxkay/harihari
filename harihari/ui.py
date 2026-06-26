"""GTK3 製の検索ウィンドウ."""

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

PIN_MARK = "\U0001F4CC "  # 📌


def _preview(text, limit=120):
    one = " ".join(text.split())
    return one[:limit] + ("…" if len(one) > limit else "")


class HarihariWindow(Gtk.Window):
    """検索ボックス + 履歴リスト。常駐し、表示/非表示を切り替える。"""

    def __init__(self, storage, on_select, on_pin=None, on_delete=None,
                 on_clear=None, width=580, height=440):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.storage = storage
        self.on_select = on_select
        self.on_pin = on_pin
        self.on_delete = on_delete
        self.on_clear = on_clear
        self._suppress_focus_out = False

        self.set_title("Harihari")
        self.set_decorated(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_default_size(width, height)
        self.set_keep_above(True)
        self.set_type_hint(Gdk.WindowTypeHint.DIALOG)

        self.connect("focus-out-event", self._on_focus_out)
        self.connect("key-press-event", self._on_key)
        self.connect("delete-event", lambda *a: self.hide_window() or True)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        vbox.set_border_width(8)
        self.add(vbox)

        self.search = Gtk.SearchEntry()
        self.search.set_placeholder_text(
            "検索…  ↑↓:選択  Enter:貼り付け  Ctrl+P:ピン  Del:削除  Esc:閉じる"
        )
        self.search.connect("search-changed", lambda *a: self.refresh())
        self.search.connect("activate", lambda *a: self._activate_selected())
        vbox.pack_start(self.search, False, False, 0)

        # 0:表示用テキスト  1:全文
        self.store = Gtk.ListStore(str, str)
        self.tree = Gtk.TreeView(model=self.store)
        self.tree.set_headers_visible(False)
        self.tree.set_activate_on_single_click(False)
        renderer = Gtk.CellRendererText()
        renderer.set_property("ellipsize", 3)  # PANGO_ELLIPSIZE_END
        col = Gtk.TreeViewColumn("item", renderer, text=0)
        self.tree.append_column(col)
        self.tree.connect("row-activated", lambda *a: self._activate_selected())

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.add(self.tree)
        vbox.pack_start(scroll, True, True, 0)

        bottom = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.status = Gtk.Label(xalign=0.0)
        self.status.get_style_context().add_class("dim-label")
        bottom.pack_start(self.status, True, True, 0)

        self.clear_btn = Gtk.Button(label="\U0001F5D1 全消去")
        self.clear_btn.set_tooltip_text("履歴を全消去 (Ctrl+Shift+Delete / ピン留めは残ります)")
        self.clear_btn.set_relief(Gtk.ReliefStyle.NONE)
        self.clear_btn.connect("clicked", lambda *a: self._on_clear())
        bottom.pack_end(self.clear_btn, False, False, 0)
        vbox.pack_start(bottom, False, False, 0)

    # ---- 表示制御 -------------------------------------------------
    def show_window(self):
        self.search.set_text("")
        self.refresh()
        self._suppress_focus_out = True
        self.show_all()
        self.present()
        self.search.grab_focus()
        GLib.timeout_add(350, self._clear_suppress)

    def hide_window(self):
        self.hide()
        return False

    def toggle_window(self):
        if self.get_visible():
            self.hide_window()
        else:
            self.show_window()

    def _clear_suppress(self):
        self._suppress_focus_out = False
        return False

    def _on_focus_out(self, *_a):
        if not self._suppress_focus_out:
            self.hide_window()
        return False

    # ---- リスト ---------------------------------------------------
    def refresh(self):
        rows = self.storage.query(self.search.get_text())
        self.store.clear()
        for it in rows:
            mark = PIN_MARK if it.get("pinned") else ""
            self.store.append([mark + _preview(it["text"]), it["text"]])
        if len(self.store):
            self.tree.set_cursor(Gtk.TreePath.new_from_indices([0]))
        self.status.set_text(f"{len(rows)} 件 / 全 {len(self.storage.items)} 件")

    def _selected_text(self):
        model, it = self.tree.get_selection().get_selected()
        if it is None:
            return None
        return model.get_value(it, 1)

    def _move(self, delta):
        n = self.store.iter_n_children(None)
        if n == 0:
            return
        model, it = self.tree.get_selection().get_selected()
        idx = 0 if it is None else model.get_path(it).get_indices()[0] + delta
        idx = max(0, min(n - 1, idx))
        path = Gtk.TreePath.new_from_indices([idx])
        self.tree.set_cursor(path)
        self.tree.scroll_to_cell(path, None, False, 0, 0)

    # ---- キー操作 -------------------------------------------------
    def _on_key(self, _w, event):
        kv = event.keyval
        ctrl = event.state & Gdk.ModifierType.CONTROL_MASK
        if kv == Gdk.KEY_Escape:
            self.hide_window()
            return True
        if kv in (Gdk.KEY_Down, Gdk.KEY_Page_Down):
            self._move(1)
            return True
        if kv in (Gdk.KEY_Up, Gdk.KEY_Page_Up):
            self._move(-1)
            return True
        if ctrl and kv in (Gdk.KEY_p, Gdk.KEY_P):
            text = self._selected_text()
            if text and self.on_pin:
                self.on_pin(text)
                self.refresh()
            return True
        if kv == Gdk.KEY_Delete and (event.state & Gdk.ModifierType.SHIFT_MASK):
            self._on_clear()
            return True
        if kv == Gdk.KEY_Delete:
            text = self._selected_text()
            if text and self.on_delete:
                self.on_delete(text)
                self.refresh()
            return True
        return False

    def _on_clear(self):
        """確認ダイアログを出してから履歴を全消去する。"""
        # ダイアログ表示中はフォーカスが外れてもウィンドウを隠さない
        self._suppress_focus_out = True
        dialog = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            text="履歴を全消去しますか？",
        )
        dialog.format_secondary_text("この操作は元に戻せません。")
        check = Gtk.CheckButton(label="ピン留めした項目も消す")
        check.set_active(False)
        dialog.get_content_area().pack_start(check, False, False, 4)
        check.show()
        resp = dialog.run()
        keep_pinned = not check.get_active()
        dialog.destroy()
        self._suppress_focus_out = False
        if resp == Gtk.ResponseType.OK:
            if self.on_clear:
                self.on_clear(keep_pinned)
            else:
                self.storage.clear(keep_pinned=keep_pinned)
            self.refresh()

    def _activate_selected(self):
        text = self._selected_text()
        if text is None:
            return
        self.hide_window()
        self.on_select(text)
