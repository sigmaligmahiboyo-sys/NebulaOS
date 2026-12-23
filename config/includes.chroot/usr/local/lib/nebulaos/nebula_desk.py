"""The desktop: icons and widgets you can drag around, add and remove."""

import json
import os
import shutil
import time
import urllib.parse
import urllib.request

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402
from gi.repository import Gtk4LayerShell as Layer  # noqa: E402

import nebula_common as nc  # noqa: E402

# Open-Meteo weather codes
SKIES = {0: "Clear", 1: "Mostly clear", 2: "Partly cloudy", 3: "Cloudy", 45: "Fog", 48: "Icy fog",
         51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle", 56: "Freezing drizzle", 57: "Freezing drizzle",
         61: "Light rain", 63: "Rain", 65: "Heavy rain", 66: "Freezing rain", 67: "Freezing rain",
         71: "Light snow", 73: "Snow", 75: "Heavy snow", 77: "Snow grains", 80: "Showers", 81: "Showers",
         82: "Heavy showers", 85: "Snow showers", 86: "Snow showers", 95: "Thunderstorm",
         96: "Storm with hail", 99: "Storm with hail"}


def fetch_json(url, params):
    with urllib.request.urlopen(url + "?" + urllib.parse.urlencode(params), timeout=10) as reply:
        return json.load(reply)


def read_weather(city, unit):
    """(temperature line, sky, high and low, place) or an explanation of what went wrong."""
    try:
        found = fetch_json("https://geocoding-api.open-meteo.com/v1/search", {"name": city, "count": 1})
        if not found.get("results"):
            return ("?", "Cannot find that city", "Check the spelling in Settings", city)
        place = found["results"][0]
        data = fetch_json("https://api.open-meteo.com/v1/forecast", {
            "latitude": place["latitude"], "longitude": place["longitude"],
            "current": "temperature_2m,weather_code", "daily": "temperature_2m_max,temperature_2m_min",
            "timezone": "auto", "forecast_days": 1,
            "temperature_unit": "fahrenheit" if unit == "Fahrenheit" else "celsius"})
        return ("%d\u00b0" % round(data["current"]["temperature_2m"]),
                SKIES.get(data["current"]["weather_code"], "Weather"),
                "High %d\u00b0   Low %d\u00b0" % (round(data["daily"]["temperature_2m_max"][0]),
                                                  round(data["daily"]["temperature_2m_min"][0])),
                place["name"])
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return ("--", "No weather right now", "Check your internet connection", city)


class DeskMixin:
    """Desktop parts of the shell. The shell provides launch(), media() and the file actions."""

    def build_desktop(self):
        win = Gtk.Window(application=self)
        win.add_css_class("nebula")
        Layer.init_for_window(win)
        Layer.set_namespace(win, "nebula-desktop")
        Layer.set_layer(win, Layer.Layer.BOTTOM)
        for edge in (Layer.Edge.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT):
            Layer.set_anchor(win, edge, True)
        Layer.set_keyboard_mode(win, Layer.KeyboardMode.ON_DEMAND)
        self.desk = Gtk.Fixed()
        self.desk.add_css_class("desk")
        self.desk.set_hexpand(True)
        self.desk.set_vexpand(True)
        self.desk.set_overflow(Gtk.Overflow.HIDDEN)
        self.icons, self.cards, self.parts = {}, {}, {}
        self.dragging = None
        self.weather = None
        self.weather_busy = False
        self.desk_size = (0, 0)

        drag = Gtk.GestureDrag(button=1)
        drag.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        drag.connect("drag-begin", self.drag_begin)
        drag.connect("drag-update", self.drag_update)
        drag.connect("drag-end", self.drag_end)
        self.desk.add_controller(drag)
        nc.on_right_click(self.desk, self.desk_menu)

        # a scroller keeps a far-off icon from stretching the window past the screen
        holder = Gtk.ScrolledWindow(child=self.desk)
        holder.set_policy(Gtk.PolicyType.EXTERNAL, Gtk.PolicyType.EXTERNAL)
        win.set_child(holder)
        self.desk_holder = holder
        win.present()
        os.makedirs(self.desktop_dir(), exist_ok=True)
        self.desk_monitor = Gio.File.new_for_path(self.desktop_dir()).monitor_directory(
            Gio.FileMonitorFlags.WATCH_MOVES, None)
        self.desk_monitor.connect("changed", lambda *_: GLib.timeout_add(300, self.fill_desktop))
        self.desk_state = None
        self.fill_widgets()
        self.fill_desktop()

    def desk_menu(self, x, y):
        conf = nc.load_settings()
        items = [("New folder", self.new_desktop_folder),
                 ("Open Files", lambda: self.launch(["nebula-files"])),
                 ("Open Terminal", lambda: self.launch(["nebula-terminal"]))]
        for name, title in nc.WIDGETS.items():
            if not conf["widgets"] or name not in conf["widget_list"]:
                items.append(("Add widget: " + title, lambda n=name: self.add_widget(n)))
        items += [("Unlock icons" if conf["desk_locked"] else "Lock icons in place",
                   lambda: nc.set_setting("desk_locked", not conf["desk_locked"])),
                  ("Tidy up icons", self.tidy_desktop),
                  ("Change wallpaper", lambda: self.launch(["nebula-settings", "look"])),
                  ("Desktop settings", lambda: self.launch(["nebula-settings", "desktop"]))]
        nc.popup_menu(self.desk, items, x, y)

    # ---- positions --------------------------------------------------------
    def load_layout(self):
        try:
            with open(nc.LAYOUT_FILE, encoding="utf-8") as fh:
                data = json.load(fh)
            return {k: v for k, v in data.items()
                    if isinstance(v, list) and len(v) == 2 and all(isinstance(n, (int, float)) for n in v)}
        except (OSError, ValueError, AttributeError):
            return {}

    def save_layout(self, data):
        try:
            os.makedirs(os.path.dirname(nc.LAYOUT_FILE), exist_ok=True)
            with open(nc.LAYOUT_FILE, "w", encoding="utf-8") as fh:
                json.dump(data, fh)
        except OSError:
            pass

    def tidy_desktop(self):
        self.save_layout({})
        self.arrange()

    def screen_size(self):
        # the visible area, not the canvas, which can be larger than the screen
        width, height = self.desk_holder.get_width(), self.desk_holder.get_height()
        if width > 100 and height > 100:
            return width, height
        monitors = Gdk.Display.get_default().get_monitors()
        if monitors.get_n_items():
            area = monitors.get_item(0).get_geometry()
            return area.width, area.height - 90
        return 1280, 630

    def arrange(self):
        """Put everything where it was left; new things take the next free space."""
        width, height = self.desk_size = self.screen_size()
        saved = self.load_layout()

        def place(widget, x, y):
            w = widget.measure(Gtk.Orientation.HORIZONTAL, -1)[1]
            h = widget.measure(Gtk.Orientation.VERTICAL, -1)[1]
            self.desk.move(widget, max(0, min(x, width - w)), max(0, min(y, height - h)))

        cell_w, cell_h = 104, nc.ICON_SIZES.get(self.settings["desk_icon_size"], 48) + 56
        rows = max(1, (height - 14) // cell_h)
        taken = [saved["icon:" + n] for n in self.icons if "icon:" + n in saved]
        slot = 0
        for name, widget in self.icons.items():
            spot = saved.get("icon:" + name)
            if not spot:
                while True:
                    spot = (14 + (slot // rows) * cell_w, 14 + (slot % rows) * cell_h)
                    slot += 1
                    if not any(abs(spot[0] - t[0]) < cell_w - 20 and abs(spot[1] - t[1]) < cell_h - 20 for t in taken):
                        break
            place(widget, *spot)

        def size(widget):
            return (widget.measure(Gtk.Orientation.HORIZONTAL, -1)[1],
                    widget.measure(Gtk.Orientation.VERTICAL, -1)[1])

        used = []  # rectangles already covered by a widget
        for name, widget in self.cards.items():
            spot = saved.get("widget:" + name)
            if spot:
                w, h = size(widget)
                place(widget, *spot)
                used.append((max(0, min(spot[0], width - w)), max(0, min(spot[1], height - h)), w, h))
        for name, widget in self.cards.items():
            if "widget:" + name in saved:
                continue
            w, h = size(widget)
            spot = self.free_spot(w, h, width, height, used)
            place(widget, *spot)
            used.append((spot[0], spot[1], w, h))

    @staticmethod
    def free_spot(w, h, width, height, used):
        """The first gap from the top right that does not cover another widget."""
        x = width - w - 20
        while x >= 0:
            y = 20
            while y + h <= height:
                hit = [r for r in used if x < r[0] + r[2] and r[0] < x + w and y < r[1] + r[3] and r[1] < y + h]
                if not hit:
                    return x, y
                y = max(r[1] + r[3] for r in hit) + 12
            x -= 40
        return max(0, width - w - 20), 20  # no room left: stack it at the top

    def drag_begin(self, _gesture, x, y):
        self.dragging = None
        if self.settings["desk_locked"]:
            return
        widget = self.desk.pick(x, y, Gtk.PickFlags.DEFAULT)
        while widget is not None and widget.get_parent() is not self.desk:
            if isinstance(widget, (Gtk.TextView, Gtk.Button, Gtk.Calendar)):
                return  # typing, clicking a control: not a drag
            widget = widget.get_parent()
        if widget is None or isinstance(widget, Gtk.Popover):
            return
        position = self.desk.get_child_position(widget)
        self.dragging = {"widget": widget, "x": position[0], "y": position[1], "moved": False}

    def drag_update(self, gesture, dx, dy):
        drag = self.dragging
        if not drag:
            return
        if not drag["moved"]:
            if abs(dx) < 8 and abs(dy) < 8:
                return
            drag["moved"] = True
            gesture.set_state(Gtk.EventSequenceState.CLAIMED)  # so letting go does not open it
        width, height = self.screen_size()
        widget = drag["widget"]
        x = max(0, min(drag["x"] + dx, width - widget.get_width()))
        y = max(0, min(drag["y"] + dy, height - widget.get_height()))
        self.desk.move(widget, x, y)

    def drag_end(self, _gesture, _dx, _dy):
        drag, self.dragging = self.dragging, None
        if not drag or not drag["moved"]:
            return
        saved = self.load_layout()
        # keep every current spot, so moving one thing never reshuffles the rest
        for prefix, group in (("icon:", self.icons), ("widget:", self.cards)):
            for name, widget in group.items():
                saved[prefix + name] = list(self.desk.get_child_position(widget))
        self.save_layout(saved)

    # ---- icons --------------------------------------------------------------
    def desktop_tile(self, key, title, gicon, on_open, menu):
        size = nc.ICON_SIZES.get(self.settings["desk_icon_size"], 48)
        tile = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        tile.set_size_request(86, -1)
        tile.append(nc.gicon_image(gicon, size, "text-x-generic"))
        tile.append(nc.label(title, xalign=0.5, chars=11))
        btn = Gtk.Button(child=tile, tooltip_text=title)
        btn.connect("clicked", lambda *_: on_open())
        nc.on_right_click(btn, lambda x, y: nc.popup_menu(btn, menu))
        self.icons[key] = btn
        self.desk.put(btn, 0, 0)

    def fill_desktop(self):
        folder = self.desktop_dir()
        try:
            names = sorted(n for n in os.listdir(folder) if not n.startswith("."))
        except OSError:
            names = []
        conf = self.settings
        state = (conf["desktop_icons"], conf["desk_home"], conf["desk_trash"], conf["desk_icon_size"], tuple(names))
        if state == self.desk_state:
            return False
        self.desk_state = state
        for widget in self.icons.values():
            self.desk.remove(widget)
        self.icons = {}
        if not conf["desktop_icons"]:
            return False
        trash_dir = os.path.join(GLib.get_user_data_dir(), "Trash", "files")

        def open_trash():
            os.makedirs(trash_dir, exist_ok=True)
            self.launch(["nebula-files", trash_dir])

        def open_home():
            self.launch(["nebula-files", os.path.expanduser("~")])

        if conf["desk_home"]:
            self.desktop_tile("//home", "Home", Gio.ThemedIcon.new("user-home"), open_home,
                              [("Open", open_home), ("Remove from desktop", lambda: nc.set_setting("desk_home", False))])
        if conf["desk_trash"]:
            self.desktop_tile("//trash", "Trash", Gio.ThemedIcon.new("user-trash"), open_trash,
                              [("Open", open_trash), ("Remove from desktop", lambda: nc.set_setting("desk_trash", False))])
        if self.live and shutil.which("calamares"):
            def install():
                self.launch(["sudo", "-E", "calamares"])
            self.desktop_tile("//install", "Install NebulaOS", Gio.ThemedIcon.new("system-software-install"),
                              install, [("Open", install)])
        for name in names[:80]:
            path = os.path.join(folder, name)
            menu = [("Open", lambda p=path: nc.open_path(p)),
                    ("Rename", lambda p=path: self.rename_item(p)),
                    ("Move to Trash", lambda p=path: nc.trash(p))]
            title, gicon = name, nc.file_gicon(path)
            if name.endswith(".desktop"):
                try:
                    info = Gio.DesktopAppInfo.new_from_filename(path)
                except TypeError:
                    info = None
                if info:
                    title, gicon = info.get_display_name(), info.get_icon()
            self.desktop_tile(name, title, gicon, lambda p=path: nc.open_path(p), menu)
        self.arrange()
        return False

    # ---- widgets ------------------------------------------------------------
    def add_widget(self, name):
        conf = nc.load_settings()
        chosen = conf["widget_list"] if conf["widgets"] else []
        conf.update(widgets=True, widget_list=[n for n in chosen if n != name] + [name])
        nc.save_settings(conf)

    def remove_widget(self, name):
        nc.set_setting("widget_list", [n for n in nc.load_settings()["widget_list"] if n != name])

    def text_line(self, key, css=None, text=""):
        line = nc.label(text, css, xalign=0.5)
        self.parts[key] = line
        return line

    def fill_widgets(self):
        conf = self.settings
        if hasattr(self, "note_source") and self.note_source:
            GLib.source_remove(self.note_source)
            self.save_note()
        for widget in self.cards.values():
            self.desk.remove(widget)
        self.cards, self.parts = {}, {}
        if not conf["widgets"]:
            return
        for name in conf["widget_list"]:
            if name not in nc.WIDGETS or name in self.cards:
                continue
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            card.add_css_class("widget")
            card.add_css_class("style-" + conf["widget_style"].lower())
            getattr(self, "widget_" + name)(card)
            nc.on_right_click(card, lambda x, y, c=card, n=name: nc.popup_menu(c, [
                ("Remove widget", lambda: self.remove_widget(n)),
                ("Desktop settings", lambda: self.launch(["nebula-settings", "desktop"]))], x, y))
            self.cards[name] = card
            self.desk.put(card, 0, 0)
        self.arrange()
        self.update_widgets()

    def widget_clock(self, card):
        card.set_size_request(260, -1)
        card.append(self.text_line("time", "bigclock"))
        card.append(self.text_line("greeting", "dim"))

    def widget_note(self, card):
        card.append(nc.label("Sticky note", "dim"))
        view = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.note_path = os.path.join(nc.CONFIG_DIR, "notes", "note.txt")
        try:
            with open(self.note_path, encoding="utf-8", errors="replace") as fh:
                view.get_buffer().set_text(fh.read(5000))
        except OSError:
            pass
        view.get_buffer().connect("changed", self.note_changed)
        scroll = Gtk.ScrolledWindow(child=view)
        scroll.set_size_request(232, 120)
        card.append(scroll)

    def note_changed(self, buffer):
        self.note_buffer = buffer
        if not getattr(self, "note_source", 0):
            self.note_source = GLib.timeout_add(800, self.save_note)

    def save_note(self):
        self.note_source = 0
        start, end = self.note_buffer.get_bounds()
        try:
            # kept in a sub-folder so saving does not make the desktop reload its settings
            os.makedirs(os.path.dirname(self.note_path), exist_ok=True)
            with open(self.note_path, "w", encoding="utf-8") as fh:
                fh.write(self.note_buffer.get_text(start, end, False))
        except OSError:
            pass
        return False

    def widget_monitor(self, card):
        card.set_size_request(260, -1)
        card.append(nc.label("System monitor", "dim"))
        for key, title in (("cpu", "Processor"), ("ram", "Memory"), ("disk", "Disk")):
            text = nc.label(title)
            bar = Gtk.ProgressBar()
            self.parts[key] = (title, text, bar)
            card.append(text)
            card.append(bar)

    def widget_music(self, card):
        card.set_size_request(260, -1)
        card.append(nc.label("Music", "dim"))
        song = nc.label("Nothing playing", chars=26)
        self.parts["song"] = song
        card.append(song)
        row = Gtk.Box(spacing=10, halign=Gtk.Align.CENTER)
        for icon_name, command in (("media-skip-backward-symbolic", "previous"),
                                   ("media-playback-start-symbolic", "play-pause"),
                                   ("media-skip-forward-symbolic", "next")):
            row.append(nc.button(nc.icon(icon_name, 18), lambda c=command: self.media(c)))
        card.append(row)

    def widget_calendar(self, card):
        card.append(nc.label("Calendar", "dim"))
        card.append(Gtk.Calendar())

    def widget_weather(self, card):
        card.set_size_request(260, -1)
        card.append(self.text_line("temp", "bigclock", "--"))
        card.append(self.text_line("sky", None, "Weather"))
        card.append(self.text_line("range", "dim"))
        card.append(self.text_line("place", "dim"))
        self.weather = None

    def update_weather(self):
        conf = self.settings
        city = conf["weather_city"].strip()
        if not city:
            self.parts["sky"].set_text("Weather")
            self.parts["range"].set_text("Set your city in Settings")
            return
        key = (city, conf["weather_unit"])
        if self.weather and self.weather[0] == key and time.monotonic() - self.weather[1] < 1800:
            return
        if self.weather_busy:
            return
        self.weather_busy = True

        def work():
            result = read_weather(*key)

            def show():
                self.weather_busy = False
                self.weather = (key, time.monotonic(), result)
                if "temp" in self.parts:
                    for part, value in zip(("temp", "sky", "range", "place"), result):
                        self.parts[part].set_text(value)
                return False
            GLib.idle_add(show)
        nc.background(work)

    def update_widgets(self, cpu=None, mem=None, disk=None):
        """Called every couple of seconds."""
        parts = self.parts
        if "time" in parts:
            parts["time"].set_text(time.strftime("%H:%M" if self.settings["clock_24h"] else "%I:%M %p"))
            hour = time.localtime().tm_hour
            word = "Good morning" if 5 <= hour < 12 else "Good afternoon" if 12 <= hour < 18 else "Good evening"
            parts["greeting"].set_text(word + " \u00b7 " + time.strftime("%A %d %B"))
        if cpu is not None:
            for key, value in (("cpu", cpu), ("ram", mem), ("disk", disk)):
                if key in parts:
                    title, text, bar = parts[key]
                    text.set_text("%s  %d%%" % (title, value * 100))
                    bar.set_fraction(value)
        if "temp" in parts:
            self.update_weather()
        if self.desk_size != self.screen_size():
            self.arrange()  # the screen was resized
