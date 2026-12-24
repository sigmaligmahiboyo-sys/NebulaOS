"""Settings pages that have tabs inside them: screen, sound, network, gaming and
performance, and advanced customise. nebula-settings mixes this class in."""
import json
import math
import os
import shutil
import signal
import struct
import subprocess
import tempfile
import wave

from gi.repository import Gio, GLib, Gtk

import nebula_common as nc

# name, package, command that installs it
GAME_TOOLS = (
    ("Steam (needs internet, large)", "steam-installer",
     "dpkg --add-architecture i386 && apt-get update && apt-get install -y steam-installer"),
    ("Lutris (game launcher)", "lutris", "apt-get update && apt-get install -y lutris"),
    ("GameMode (boosts games)", "gamemode", "apt-get update && apt-get install -y gamemode"),
    ("MangoHud (frame rate display)", "mangohud", "apt-get update && apt-get install -y mangohud"),
    ("RetroArch (old consoles)", "retroarch", "apt-get update && apt-get install -y retroarch"),
)
DNS = {"Automatic": "", "Cloudflare (1.1.1.1)": "1.1.1.1 1.0.0.1", "Google (8.8.8.8)": "8.8.8.8 8.8.4.4",
       "Quad9, blocks bad sites": "9.9.9.9 149.112.112.112"}
SHORTCUTS = (("Super", "Start menu"), ("Super + Enter", "Terminal"), ("Super + F", "Files"),
             ("Super + Q", "Close window"), ("Super + Up", "Maximise"), ("Super + Down", "Minimise"),
             ("Super + Left or Right", "Snap to half the screen"), ("Print Screen", "Screenshot"))
# everything the advanced pages can change (used by Reset)
TWEAKS = (
    "title_size", "title_font_size", "window_colour", "font_name", "icon_theme", "cursor_size", "shadows",
    "placement", "focus_mouse", "win_gap", "double_click", "snap_range", "top_maximise", "edge_resistance",
    "bar_gap", "bar_radius", "bar_opacity", "bar_icon", "bar_labels", "bar_colour", "bar_border",
    "task_minimise", "show_seconds", "menu_place", "menu_height", "menu_columns", "menu_places",
    "show_all_apps", "widget_opacity", "desk_icon_size", "pointer_speed", "natural_scroll", "left_handed",
    "tap_click", "repeat_rate", "repeat_delay", "numlock", "super_menu", "term_font_size", "term_cursor",
    "term_blink", "term_scrollback", "startup_apps",
)


def installed(package):
    return "install ok installed" in nc.run(["dpkg-query", "-W", "-f", "${Status}", package])


def tone(path, side):
    """A short beep on the left or right speaker."""
    rate = 22050
    frames = bytearray()
    for n in range(rate // 2):
        value = int(9000 * math.sin(2 * math.pi * 520 * n / rate) * min(1, n / 500, (rate // 2 - n) / 500))
        frames += struct.pack("<hh", value if side == "left" else 0, value if side == "right" else 0)
    with wave.open(path, "wb") as fh:
        fh.setnchannels(2)
        fh.setsampwidth(2)
        fh.setframerate(rate)
        fh.writeframes(bytes(frames))


class PagesMixin:
    # ---- the tab bar inside a page --------------------------------------
    def tabbed(self, box, tabs):
        stack = Gtk.Stack(vhomogeneous=False, transition_type=Gtk.StackTransitionType.CROSSFADE)
        bar = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=8,
                          min_children_per_line=3, column_spacing=2, row_spacing=2)
        first = None
        builders = {}

        def show(name):
            stack.set_visible_child_name(name)
            builder, page = builders.pop(name, (None, None))
            if builder:
                builder(page)

        for index, (title, builder) in enumerate(tabs):
            name = "tab%d" % index
            page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            builders[name] = (builder, page)
            stack.add_named(page, name)
            toggle = Gtk.ToggleButton(label=title)
            toggle.add_css_class("subtab")
            if first:
                toggle.set_group(first)
            else:
                first = toggle
            toggle.connect("toggled", lambda t, n=name: t.get_active() and show(n))
            bar.append(toggle)
        box.append(bar)
        box.append(stack)
        first.set_active(True)

    def heading(self, box, text):
        box.append(nc.label(text, "title"))

    def choice(self, box, title, key, options, after=None):
        """A drop-down tied to one setting. options is a list, or {label: value}."""
        table = options if isinstance(options, dict) else {o: o for o in options}
        current = nc.load_settings()[key]

        def change(label):
            nc.set_setting(key, table[label])
            if after:
                after()
        self.dropdown(box, title, list(table), next((k for k, v in table.items() if v == current), None), change)

    def flip(self, box, title, key, after=None):
        def change(value):
            nc.set_setting(key, value)
            if after:
                after()
        self.switch(box, title, nc.load_settings()[key], change)

    def note(self, box, text):
        box.append(nc.label(text, "dim"))

    # ---- screen ----------------------------------------------------------
    def tabbed_display(self, box):
        self.tabbed(box, [("Resolution", self.page_display), ("Size and rotation", self.tab_scale),
                          ("Night light", self.tab_night), ("Brightness", self.tab_brightness),
                          ("About this screen", self.tab_screen_info)])

    def outputs(self):
        return [line.split()[0] for line in nc.run(["wlr-randr"]).splitlines() if line and not line[0].isspace()]

    def tab_scale(self, box):
        screens = self.outputs()
        if not screens:
            self.note(box, "Screen settings are available inside the Nebula DE session.")
            return

        def apply(flag, value):
            for screen in screens:
                nc.spawn(["wlr-randr", "--output", screen, flag, value])
        sizes = {"100% (normal)": "1", "125%": "1.25", "150%": "1.5", "175%": "1.75", "200%": "2"}
        self.dropdown(box, "Screen scale (bigger everything)", list(sizes), "100% (normal)",
                      lambda k: apply("--scale", sizes[k]))
        turns = {"Normal": "normal", "Turned right": "90", "Upside down": "180", "Turned left": "270"}
        self.dropdown(box, "Screen rotation", list(turns), "Normal", lambda k: apply("--transform", turns[k]))
        self.note(box, "These last until you log out, so a wrong choice cannot lock you out.")

    def tab_night(self, box):
        self.flip(box, "Night light (warmer colours)", "night_light")
        self.slider(box, "Warmth: lower is warmer", "night_temp", 2500, 6000)
        self.note(box, "Night light needs a real screen driver. Many virtual machines cannot show it.")

    def tab_brightness(self, box):
        level = nc.run(["brightnessctl", "--class=backlight", "-m"])
        if not level:
            self.note(box, "No brightness control here. Desktops and virtual machines set it on the monitor.")
            return
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 5, 100, 1)
        scale.set_size_request(260, -1)
        try:
            scale.set_value(int(level.split(",")[3].rstrip("%")))
        except (IndexError, ValueError):
            scale.set_value(100)
        scale.connect("value-changed", lambda s: nc.spawn(
            ["brightnessctl", "--class=backlight", "set", "%d%%" % s.get_value()]))
        self.row(box, "Brightness", scale)

    def tab_screen_info(self, box):
        self.note(box, nc.run(["wlr-randr"]) or "No screen details available here.")

    # ---- sound -----------------------------------------------------------
    def tabbed_sound(self, box):
        self.tabbed(box, [("Devices", self.page_sound), ("Apps", self.tab_app_volume),
                          ("Test and mute", self.tab_sound_test), ("Extra", self.tab_sound_extra)])

    def tab_app_volume(self, box):
        rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)

        def fill():
            nc.clear(rows)
            try:
                streams = json.loads(nc.run(["pactl", "-f", "json", "list", "sink-inputs"]) or "[]")
            except ValueError:
                streams = []
            for stream in streams:
                props = stream.get("properties", {})
                title = props.get("application.name") or props.get("media.name") or "App"
                number = str(stream.get("index"))
                scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
                scale.set_size_request(240, -1)
                volume = next(iter(stream.get("volume", {}).values()), {})
                try:
                    scale.set_value(int(str(volume.get("value_percent", "100%")).rstrip("%")))
                except ValueError:
                    scale.set_value(100)
                scale.connect("value-changed", lambda s, n=number: nc.spawn(
                    ["pactl", "set-sink-input-volume", n, "%d%%" % s.get_value()]))
                self.row(rows, title, scale)
            if not streams:
                self.note(rows, "Nothing is playing. Start some music or a video, then press Refresh.")
        box.append(nc.button("Refresh", fill, css="accent"))
        box.append(rows)
        fill()

    def tab_sound_test(self, box):
        def play(side):
            path = os.path.join(tempfile.gettempdir(), "nebula-%s-%d.wav" % (side, os.getuid()))
            try:
                tone(path, side)
            except OSError:
                return
            nc.spawn(["paplay", path])
        for side in ("left", "right"):
            self.row(box, "Test the %s speaker" % side, nc.button("Play", lambda s=side: play(s)))
        for title, kind in (("Mute or unmute speakers", "sink"), ("Mute or unmute microphone", "source")):
            self.row(box, title, nc.button("Toggle", lambda k=kind: nc.spawn(
                ["pactl", "set-%s-mute" % k, "@DEFAULT_%s@" % k.upper(), "toggle"])))

    def tab_sound_extra(self, box):
        self.row(box, "Boost speakers to 130%", nc.button("Boost", lambda: nc.spawn(
            ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "130%"])))
        self.row(box, "Back to 70%", nc.button("Reset", lambda: nc.spawn(
            ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "70%"])))
        self.row(box, "Sound not working?", nc.button("Restart sound", lambda: nc.spawn(
            ["systemctl", "--user", "restart", "pipewire", "pipewire-pulse", "wireplumber"])))

    # ---- network ---------------------------------------------------------
    def tabbed_network(self, box):
        self.tabbed(box, [("Wi-Fi", self.page_network), ("Details", self.tab_net_info),
                          ("DNS", self.tab_dns), ("Tools", self.tab_net_tools)])

    def tab_net_info(self, box):
        wanted = {"GENERAL.DEVICE": "Device", "GENERAL.HWADDR": "Hardware address", "GENERAL.STATE": "State",
                  "IP4.ADDRESS[1]": "Your address", "IP4.GATEWAY": "Router", "IP4.DNS[1]": "DNS server"}

        def show(out):
            for line in out.splitlines():
                key, _, value = line.partition(":")
                if key == "GENERAL.DEVICE" and value != "lo":
                    self.heading(box, value)
                if key in wanted and value and not value.startswith("00:00:00"):
                    self.row(box, wanted[key], nc.label(value, "dim"))
        self.fetch(lambda: nc.run(["nmcli", "-t", "device", "show"]), show)

    def tab_dns(self, box):
        message = nc.label("", "dim", chars=60)

        def apply(label):
            servers = DNS[label]
            active = [line.rsplit(":", 1)[0] for line in
                      nc.run(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show", "--active"]).splitlines()
                      if line.endswith(("ethernet", "wireless"))]
            if not active:
                message.set_text("Connect to a network first.")
                return
            name = active[0].replace("\\:", ":")
            self.command(["sh", "-c",
                          'nmcli connection modify "$1" ipv4.dns "$2" ipv4.ignore-auto-dns "$3" '
                          '&& nmcli connection up "$1"', "dns", name, servers, "yes" if servers else "no"], message)
        choose = Gtk.DropDown.new_from_strings(list(DNS))
        self.row(box, "DNS server", choose)
        box.append(nc.button("Apply", lambda: apply(list(DNS)[choose.get_selected()]), css="accent"))
        box.append(message)
        self.note(box, "DNS turns website names into addresses. Changing it can make pages load faster.")

    def tab_net_tools(self, box):
        message = nc.label("", "dim", chars=60)
        self.row(box, "Test the internet", nc.button("Ping", lambda: self.command(
            ["ping", "-c", "3", "-W", "3", "deb.debian.org"], message), css="accent"))
        self.row(box, "Aeroplane mode on", nc.button("Turn on", lambda: self.command(
            ["nmcli", "radio", "all", "off"], message)))
        self.row(box, "Aeroplane mode off", nc.button("Turn off", lambda: self.command(
            ["nmcli", "radio", "all", "on"], message)))
        self.row(box, "Restart networking", nc.button("Restart", lambda: self.command(
            ["sh", "-c", "nmcli networking off && sleep 2 && nmcli networking on"], message)))
        box.append(message)

    # ---- gaming and performance ------------------------------------------
    def tabbed_gaming(self, box):
        self.tabbed(box, [("Performance", self.tab_performance), ("Games", self.tab_games),
                          ("Running now", self.tab_processes), ("Graphics", self.tab_graphics)])

    def game_mode(self, on):
        """Turn the eye candy off while playing, and put it back after."""
        data = nc.load_settings()
        keys = ("animations", "shadows", "widgets", "pet")
        if on:
            data["game_saved"] = {key: data[key] for key in keys}
            data.update({key: False for key in keys})
        else:
            data.update(data["game_saved"])
            data["game_saved"] = {}
        data["game_mode"] = on
        nc.save_settings(data)
        nc.spawn(["powerprofilesctl", "set", "performance" if on else "balanced"])
        self.apply_windows()

    def tab_performance(self, box):
        self.switch(box, "Game mode (full speed, no effects)", nc.load_settings()["game_mode"], self.game_mode)
        modes = [m for m in ("power-saver", "balanced", "performance")
                 if m in nc.run(["powerprofilesctl", "list"])]
        if modes:
            self.dropdown(box, "Power mode", modes, nc.run(["powerprofilesctl", "get"]),
                          lambda m: nc.spawn(["powerprofilesctl", "set", m]))
        self.flip(box, "Animations", "animations")
        self.flip(box, "Window shadows", "shadows", self.apply_windows)
        self.flip(box, "Desktop widgets", "widgets")
        memory = nc.label("", "dim")
        self.row(box, "Memory in use", memory)

        def tick():
            try:
                with open("/proc/meminfo", encoding="utf-8") as fh:
                    info = {line.split(":")[0]: int(line.split()[1]) for line in fh}
                used = info["MemTotal"] - info["MemAvailable"]
                memory.set_text("%.1f of %.1f GB" % (used / 1048576, info["MemTotal"] / 1048576))
            except (OSError, KeyError, ValueError, IndexError):
                memory.set_text("unknown")
            return memory.get_root() is not None
        tick()
        GLib.timeout_add_seconds(2, tick)

    def tab_games(self, box):
        message = nc.label("", "dim", chars=60)
        rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)

        def fill():
            nc.clear(rows)
            for title, package, script in GAME_TOOLS:
                if installed(package):
                    self.row(rows, title, nc.label("Installed", "dim"))
                else:
                    self.row(rows, title, nc.button("Install", lambda s=script: self.install(s, message, fill)))
        box.append(rows)
        box.append(message)
        fill()

    def install(self, script, message, done):
        message.set_text("Installing. This can take a few minutes...")

        def work():
            try:
                out = subprocess.run(["pkexec", "sh", "-c", "export DEBIAN_FRONTEND=noninteractive; " + script],
                                     capture_output=True, text=True, errors="replace", check=False)
                return "Installed" if out.returncode == 0 else "Could not install it. Check the internet."
            except OSError:
                return "Could not start the installer"

        def show(text):
            message.set_text(text)
            done()
        self.fetch(work, show)

    def tab_processes(self, box):
        rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)

        def stop(pid):
            try:
                os.kill(pid, signal.SIGTERM)
            except OSError:
                pass
            GLib.timeout_add(700, lambda: fill() and False)

        def fill():
            nc.clear(rows)
            out = nc.run(["ps", "-u", str(os.getuid()), "-o", "pid=,pcpu=,rss=,comm=", "--sort=-rss"])
            keep = ("labwc", "wayfire", "nebula-shell", "nebulaos-sessio", "dbus-daemon", "systemd", "pipewire")
            shown = 0
            for line in out.splitlines():
                parts = line.split(None, 3)
                if len(parts) < 4 or parts[3].startswith(keep) or int(parts[0]) == os.getpid():
                    continue
                title = "%s   %d MB   CPU %s%%" % (parts[3], int(parts[2]) // 1024, parts[1])
                self.row(rows, title, nc.button("Stop", lambda p=int(parts[0]): stop(p)))
                shown += 1
                if shown == 8:
                    break
        box.append(nc.button("Refresh", fill, css="accent"))
        self.note(box, "Your biggest programs. Stop closes one without saving.")
        box.append(rows)
        fill()

    def tab_graphics(self, box):
        self.row(box, "3D acceleration", nc.label(
            "Yes" if nc.run(["nebulaos-gpu"]) == "hardware" else "No (software drawing)", "dim"))
        cards = [line.split(": ", 1)[-1] for line in nc.run(["lspci"]).splitlines()
                 if "VGA" in line or "3D controller" in line or "Display controller" in line]
        for card in cards or ["No graphics card details"]:
            self.note(box, card)
        self.note(box, "In a virtual machine, turn on 3D acceleration in the machine's settings for smoother games.")

    # ---- advanced customise ----------------------------------------------
    def tabbed_advanced(self, box):
        self.tabbed(box, [("Windows", self.tab_windows), ("Look", self.tab_looks), ("Taskbar", self.tab_bar),
                          ("Start menu", self.tab_menu), ("Desktop", self.tab_desktop),
                          ("Mouse and keys", self.tab_input), ("Terminal", self.tab_terminal),
                          ("Startup apps", self.tab_startup), ("Backup and reset", self.tab_backup)])

    def apply_windows(self):
        """Redraw this window and tell the window manager to read its new settings."""
        nc.apply_css(nc.BASE_CSS)

        def apply():
            nc.run(["nebulaos-wmconfig"])
            nc.run(["labwc", "--reconfigure"])
        nc.background(apply)

    def tab_windows(self, box):
        wm = self.apply_windows
        self.choice(box, "Title bar and button size", "title_size", list(nc.TITLE_SIZES), wm)
        self.slider(box, "Title text size", "title_font_size", 8, 18, wm)
        self.choice(box, "New windows open", "placement", list(nc.PLACEMENTS), wm)
        self.choice(box, "Double-click a title bar to", "double_click", ["Maximise", "Minimise", "Nothing"], wm)
        self.flip(box, "Point at a window to select it", "focus_mouse", wm)
        self.flip(box, "Window shadows", "shadows", wm)
        self.slider(box, "Space around snapped windows", "win_gap", 0, 30, wm)
        self.slider(box, "Snap distance at screen edges (0 = off)", "snap_range", 0, 40, wm)
        self.flip(box, "Dragging to the top maximises", "top_maximise", wm)
        self.slider(box, "Stickiness of screen edges", "edge_resistance", 0, 60, wm)

    def tab_looks(self, box):
        def font():
            nc.spawn(["gsettings", "set", "org.gnome.desktop.interface", "font-name",
                      nc.load_settings()["font_name"] + " 11"])
            self.apply_windows()

        def cursor():
            nc.spawn(["gsettings", "set", "org.gnome.desktop.interface", "cursor-size",
                      str(nc.load_settings()["cursor_size"])])
            nc.apply_css(nc.BASE_CSS)
        self.choice(box, "Window colour", "window_colour", list(nc.WINDOW_COLOURS), self.apply_windows)
        self.choice(box, "Font", "font_name", nc.FONTS, font)
        self.choice(box, "Icon style", "icon_theme", nc.ICON_THEMES, lambda: nc.apply_css(nc.BASE_CSS))
        self.slider(box, "Pointer size (log out for all apps)", "cursor_size", 16, 48, cursor)

    def tab_bar(self, box):
        self.choice(box, "Colour", "bar_colour", list(nc.BAR_COLOURS))
        self.flip(box, "Outline", "bar_border")
        self.slider(box, "Gap from the screen edge", "bar_gap", 0, 30)
        self.slider(box, "Roundness", "bar_radius", 0, 30)
        self.slider(box, "Solidness", "bar_opacity", 30, 100)
        self.slider(box, "Icon size", "bar_icon", 18, 44)
        self.flip(box, "App names next to open apps", "bar_labels")
        self.flip(box, "Clicking the app you are using minimises it", "task_minimise")
        self.flip(box, "Clock shows seconds", "show_seconds")
        box.append(nc.button("Move things around the taskbar",
                             lambda: self.stack.set_visible_child_name("taskbar")))

    def tab_menu(self, box):
        self.choice(box, "Opens", "menu_place", ["Follow the Start button", "Centre"])
        self.slider(box, "Height", "menu_height", 260, 600)
        self.slider(box, "Apps across", "menu_columns", 4, 6)
        self.flip(box, "Show Documents, Downloads and friends", "menu_places")
        self.flip(box, "Also list tools that double up NebulaOS ones", "show_all_apps")

    def tab_desktop(self, box):
        self.choice(box, "Icon size", "desk_icon_size", list(nc.ICON_SIZES))
        self.slider(box, "Widget solidness", "widget_opacity", 30, 100)
        self.flip(box, "Desktop widgets", "widgets")
        box.append(nc.button("Choose widgets and icons", lambda: self.stack.set_visible_child_name("desktop")))

    def tab_input(self, box):
        wm = self.apply_windows
        self.heading(box, "Mouse and touchpad")
        self.slider(box, "Pointer speed", "pointer_speed", -10, 10, wm)
        self.flip(box, "Natural (reversed) scrolling", "natural_scroll", wm)
        self.flip(box, "Left-handed buttons", "left_handed", wm)
        self.flip(box, "Tap the touchpad to click", "tap_click", wm)
        self.heading(box, "Keyboard")
        self.slider(box, "Key repeat speed", "repeat_rate", 10, 60, wm)
        self.slider(box, "Wait before repeating (ms)", "repeat_delay", 150, 1000, wm)
        self.flip(box, "Num Lock on at start", "numlock", wm)
        self.flip(box, "Super key opens the Start menu", "super_menu", wm)
        self.heading(box, "Shortcuts")
        for keys, what in SHORTCUTS:
            self.row(box, what, nc.label(keys, "dim"))

    def tab_terminal(self, box):
        self.slider(box, "Text size", "term_font_size", 8, 22)
        self.choice(box, "Cursor shape", "term_cursor", ["Block", "Line", "Underline"])
        self.flip(box, "Blinking cursor", "term_blink")
        self.choice(box, "Lines you can scroll back", "term_scrollback",
                    {"1,000": 1000, "10,000": 10000, "100,000": 100000})
        self.note(box, "Close and reopen Terminal to see these. Colours are in Terminal's own header.")

    def tab_startup(self, box):
        self.note(box, "Apps switched on here open by themselves when you log in.")
        for info in nc.menu_apps():
            app_id = info.get_id()[:-8]

            def change(on, app_id=app_id):
                chosen = [a for a in nc.load_settings()["startup_apps"] if a != app_id]
                nc.set_setting("startup_apps", chosen + [app_id] if on else chosen)
            self.switch(box, info.get_display_name(), app_id in nc.load_settings()["startup_apps"], change)

    def tab_backup(self, box):
        documents = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS) \
            or os.path.expanduser("~/Documents")
        path = os.path.join(documents, "nebula-settings-backup.json")
        message = nc.label("", "dim", chars=60)

        def save():
            try:
                os.makedirs(documents, exist_ok=True)
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(nc.load_settings(), fh, indent=2)
                message.set_text("Saved to Documents")
            except OSError:
                message.set_text("Could not save the backup")

        def load():
            try:
                with open(path, encoding="utf-8") as fh:
                    saved = json.load(fh)
                data = nc.load_settings()
                data.update({k: v for k, v in saved.items()
                             if k in nc.DEFAULTS and isinstance(v, type(nc.DEFAULTS[k]))})
                nc.save_settings(data)
                self.apply_windows()
                message.set_text("Settings restored")
            except (OSError, ValueError, AttributeError):
                message.set_text("No usable backup found in Documents")

        def reset():
            data = nc.load_settings()
            data.update({key: nc.DEFAULTS[key] for key in TWEAKS})
            nc.save_settings(data)
            self.apply_windows()
            message.set_text("Advanced settings are back to normal. Reopen Settings to see the controls.")
        self.row(box, "Save all your settings", nc.button("Save backup", save, css="accent"))
        self.row(box, "Bring them back", nc.button("Restore backup", load))
        self.row(box, "Undo every advanced tweak", nc.button("Reset", reset))
        box.append(message)
