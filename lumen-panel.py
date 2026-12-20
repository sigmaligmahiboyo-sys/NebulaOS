#!/usr/bin/env python3
"""Lumen panel: Mint-style start menu, taskbar, clock. GTK3 + libwnck."""
import subprocess, os
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Wnck", "3.0")
from gi.repository import Gtk, Gdk, Gio, GLib, Wnck

HEIGHT = 42
CSS = "/usr/share/lumen/lumen-menu.css"
if not os.path.exists(CSS):
    CSS = os.path.join(os.path.dirname(__file__), "lumen-menu.css")

CATEGORIES = [
    ("Internet", "Network"), ("Office", "Office"), ("Media", "AudioVideo"),
    ("Graphics", "Graphics"), ("Development", "Development"),
    ("Games", "Game"), ("System", "System"), ("Settings", "Settings"),
    ("Accessories", "Utility"),
]

class Panel(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.get_style_context().add_class("lumen-panel")
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.set_decorated(False)
        self.stick()
        screen = Gdk.Screen.get_default()
        self.width = screen.get_width()
        self.set_default_size(self.width, HEIGHT)
        self.move(0, screen.get_height() - HEIGHT)
        self.connect("realize", self.set_struts)

        box = Gtk.Box(spacing=0)
        self.add(box)

        self.start = Gtk.Button(label="  Lumen  ")
        self.start.get_style_context().add_class("start")
        self.start.connect("clicked", self.show_menu)
        box.pack_start(self.start, False, False, 0)

        self.tasks = Gtk.Box(spacing=0)
        box.pack_start(self.tasks, True, True, 6)

        self.clock = Gtk.Label()
        self.clock.get_style_context().add_class("clock")
        box.pack_end(self.clock, False, False, 0)
        GLib.timeout_add_seconds(1, self.tick); self.tick()

        self.wnck = Wnck.Screen.get_default()
        self.wnck.force_update()
        for sig in ("window-opened", "window-closed", "active-window-changed"):
            self.wnck.connect(sig, lambda *a: self.refresh_tasks())
        self.refresh_tasks()

    def set_struts(self, *_):
        xid = self.get_window().get_xid()
        v = "0,0,0,%d,0,0,0,0,0,0,%d,%d" % (HEIGHT, 0, self.width - 1)
        subprocess.Popen(["xprop", "-id", str(xid), "-f", "_NET_WM_STRUT_PARTIAL",
                          "32c", "-set", "_NET_WM_STRUT_PARTIAL", v])

    def tick(self):
        self.clock.set_text(GLib.DateTime.new_now_local().format("%a %d %b  %H:%M"))
        return True

    def refresh_tasks(self):
        for c in self.tasks.get_children():
            self.tasks.remove(c)
        active = self.wnck.get_active_window()
        for w in self.wnck.get_windows():
            if w.is_skip_tasklist() or w.get_window_type() != Wnck.WindowType.NORMAL:
                continue
            b = Gtk.ToggleButton(label=(w.get_name() or "")[:22])
            b.get_style_context().add_class("task")
            b.set_active(w == active)
            b.connect("clicked", self.toggle_window, w)
            self.tasks.pack_start(b, False, False, 0)
        self.tasks.show_all()

    def toggle_window(self, _b, w):
        if w.is_active():
            w.minimize()
        else:
            w.activate(Gtk.get_current_event_time())

    def show_menu(self, _b):
        menu = Gtk.Menu()
        apps = [a for a in Gio.AppInfo.get_all() if a.should_show()]
        for label, cat in CATEGORIES:
            items = [a for a in apps if cat in (getattr(a, "get_categories", lambda: "")() or "")]
            if not items:
                continue
            sub = Gtk.Menu()
            for a in sorted(items, key=lambda x: x.get_name().lower()):
                mi = Gtk.MenuItem(label=a.get_name())
                mi.connect("activate", lambda _m, app=a: app.launch([], None))
                sub.append(mi)
            head = Gtk.MenuItem(label=label)
            head.set_submenu(sub)
            menu.append(head)
        menu.append(Gtk.SeparatorMenuItem())
        for text, cmd in (("Log out", "openbox --exit"), ("Restart", "systemctl reboot"),
                          ("Shut down", "systemctl poweroff")):
            mi = Gtk.MenuItem(label=text)
            mi.connect("activate", lambda _m, c=cmd: subprocess.Popen(c.split()))
            menu.append(mi)
        menu.show_all()
        menu.popup_at_widget(self.start, Gdk.Gravity.NORTH_WEST, Gdk.Gravity.SOUTH_WEST, None)

if __name__ == "__main__":
    prov = Gtk.CssProvider()
    prov.load_from_path(CSS)
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    p = Panel()
    p.show_all()
    Gtk.main()
