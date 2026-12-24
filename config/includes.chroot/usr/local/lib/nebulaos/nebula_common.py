"""Shared settings, theme and small widgets for the Nebula desktop and its apps."""

import copy
import json
import os
import re
import subprocess
import tempfile
import threading

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

CONFIG_DIR = os.path.join(GLib.get_user_config_dir(), "nebula")
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.json")
DEFAULT_WALLPAPER = "/usr/share/backgrounds/nebulaos/nebula.png"
LIGHT = os.environ.get("NEBULA_LIGHT") == "1"

DEFAULTS = {
    "pinned": [
        "firefox-esr", "org.nebulaos.Files", "org.nebulaos.Terminal",
        "org.nebulaos.Store", "org.nebulaos.Settings",
    ],
    "wallpaper": DEFAULT_WALLPAPER,
    "accent": "Violet",
    "desktop_icons": True,
    "clock_24h": True,
    "show_stats": True,
    "wm": "rounded",
    "pet_kind": "Nova",
    "term_theme": "Nebula",
    "term_zoom": 1.0,
    "sort": "Name",
    "animations": True,
    "keyboard": "",
    "lock_minutes": 0,
    "resolution": "",
    "bar_position": "Bottom",
    "bar_size": "Normal",
    "bar_glass": False,
    "start_text": "\u2726 Nebula",
    "buttons_left": False,
    "corners": 14,
    "accent_custom": "#7c3aed",
    "pet": True,
    "widgets": True,
    "widget_list": ["clock", "note"],
    "widget_style": "Dark",
    "weather_city": "",
    "weather_unit": "Celsius",
    "desk_locked": False,
    "desk_home": True,
    "desk_trash": True,
    "desk_icon_size": "Normal",
    "layout_reset": 0,
    "bar_autohide": False,
    "bar_layout": [["start", "Start"], ["pinned", "Start"], ["tasks", "Middle"], ["pet", "End"],
                   ["music", "End"], ["stats", "End"], ["tray", "End"], ["clock", "End"]],
    "clock_date": True,
    "menu_columns": 5,
    "text_size": "Normal",
    "title_size": "Normal",
    "window_colour": "Nebula",
    "font_name": "Noto Sans",
    "icon_theme": "Papirus-Dark",
    "cursor_size": 24,
    "bar_gap": 10,
    "bar_icon": 28,
    "bar_radius": 20,
    "bar_opacity": 98,
    "bar_labels": False,
    "task_minimise": True,
    "menu_place": "Follow the Start button",
    "menu_height": 390,
    "shadows": True,
    "focus_mouse": False,
    "placement": "Middle of the screen",
    "win_gap": 6,
    "show_all_apps": False,
    "title_font_size": 11, "double_click": "Maximise", "snap_range": 10, "top_maximise": True,
    "edge_resistance": 20, "bar_colour": "Nebula", "bar_border": True, "show_seconds": False,
    "menu_places": True, "widget_opacity": 100, "night_light": False, "night_temp": 4000,
    "game_mode": False, "game_saved": {}, "pointer_speed": 0, "natural_scroll": False,
    "left_handed": False, "tap_click": True, "repeat_rate": 25, "repeat_delay": 600, "numlock": False,
    "super_menu": True, "term_font_size": 11, "term_cursor": "Block", "term_blink": True,
    "term_scrollback": 10000, "startup_apps": [],
    "folders": {
        "Tools": ["org.nebulaos.Notes", "org.nebulaos.Clock", "org.nebulaos.Paint", "org.xfce.mousepad", "org.gnome.Evince", "org.gnome.Loupe", "galculator", "org.gnome.DiskUtility"],
        "System": ["org.nebulaos.Files", "org.nebulaos.Terminal", "org.nebulaos.Settings", "org.nebulaos.Store", "nebulaos-welcome"],
    },
}

WIDGETS = {"clock": "Clock", "note": "Sticky note", "monitor": "System monitor", "music": "Music",
           "weather": "Weather", "calendar": "Calendar"}
BAR_ITEMS = {"start": "Start button", "pinned": "Pinned apps", "tasks": "Open apps", "pet": "Pet",
             "music": "Music", "stats": "CPU and memory", "tray": "Wi-Fi, sound and power", "clock": "Clock"}
ICON_SIZES = {"Small": 36, "Normal": 48, "Large": 64}
TEXT_SIZES = {"Small": 0.9, "Normal": 1.0, "Large": 1.15, "Extra large": 1.3}
LAYOUT_FILE = os.path.join(CONFIG_DIR, "desktop", "layout.json")


def bar_layout(data):
    """The saved taskbar arrangement with anything unknown dropped and anything missing added."""
    seen, result = set(), []
    for entry in data["bar_layout"] + DEFAULTS["bar_layout"]:
        if (isinstance(entry, list) and len(entry) == 2 and entry[0] in BAR_ITEMS and entry[0] not in seen
                and entry[1] in ("Start", "Middle", "End", "Hidden")):
            zone = "Start" if entry[0] == "start" and entry[1] == "Hidden" else entry[1]
            seen.add(entry[0])
            result.append([entry[0], zone])
    return result


def add_to_desktop(info, folder=None):
    """Put a shortcut to an installed application on the desktop."""
    source = info.get_filename()
    folder = folder or GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DESKTOP) or os.path.expanduser("~/Desktop")
    if source:
        try:
            os.makedirs(folder, exist_ok=True)
            os.symlink(source, free_path(folder, os.path.basename(source)))
        except OSError:
            pass


# title bar height, round button size, button cell (labwc), symbol size
TITLE_SIZES = {"Compact": (30, 22, 26, 12), "Normal": (36, 26, 32, 14), "Large": (46, 34, 40, 18)}
# window background, title bar, side bar
WINDOW_COLOURS = {
    "Nebula": ("#141129", "#1b1640", "#100d23"), "Midnight": ("#0b0d17", "#121628", "#080a12"),
    "Charcoal": ("#1c1c22", "#26262e", "#16161b"), "Plum": ("#21112b", "#2e183d", "#190c21"),
    "Ocean": ("#0d1b2a", "#14293f", "#09131f"), "Forest": ("#0f1f1a", "#172f27", "#0a1713"),
}
BAR_COLOURS = {"Nebula": "17, 14, 36", "Black": "5, 5, 9", "Plum": "44, 16, 56", "Ocean": "10, 32, 54",
               "Forest": "12, 36, 28", "Slate": "36, 38, 48"}
FONTS = ["Noto Sans", "Noto Serif", "Noto Sans Mono", "DejaVu Sans"]
ICON_THEMES = ["Papirus-Dark", "Papirus", "Papirus-Light", "Adwaita"]
PLACEMENTS = {"Middle of the screen": "center", "Where there is room": "automatic", "At the pointer": "cursor"}
# Tools from other desktops that would double up the NebulaOS ones
OTHER_TOOLS = {
    "systemsettings", "kdesystemsettings", "org.gnome.settings", "gnome-control-center", "xfce-settings-manager",
    "lxqt-config", "cinnamon-settings", "org.gnome.software", "gnome-software", "synaptic", "bssh", "bvnc",
    "avahi-discover", "lstopo", "qv4l2", "qvidcap",
}
KEEP_APPS = {"org.kde.kdenlive", "kdenlive", "org.kde.krita", "krita"}


def is_extra(app_id, categories):
    """True for a second terminal, file manager, settings or KDE tool."""
    low = app_id.lower()
    if low.startswith(("org.nebulaos", "nebulaos")) or low in KEEP_APPS:
        return False
    if set((categories or "").split(";")) & {"TerminalEmulator", "FileManager", "KDE", "PackageManager"}:
        return True
    return low in OTHER_TOOLS or low.startswith(("org.kde.", "plasma", "kcm_"))


def menu_apps():
    """Installed apps for menus and lists, without doubles."""
    show_all = load_settings()["show_all_apps"]
    found = [a for a in Gio.AppInfo.get_all() if a.should_show() and a.get_id()]
    # NebulaOS apps first, so they win when two apps share a name
    found.sort(key=lambda a: (a.get_display_name().lower(), not a.get_id().startswith("org.nebulaos")))
    result, names = [], set()
    for info in found:
        categories = info.get_categories() if hasattr(info, "get_categories") else ""
        name = info.get_display_name().lower()
        if not show_all and (name in names or is_extra(info.get_id()[:-8], categories)):
            continue
        names.add(name)
        result.append(info)
    return result


def app_css(data):
    """Window colour, font and a title bar whose buttons fit its height."""
    window, header, side = WINDOW_COLOURS.get(data["window_colour"], WINDOW_COLOURS["Nebula"])
    bar, circle, _cell, glyph = TITLE_SIZES.get(data["title_size"], TITLE_SIZES["Normal"])
    font = data["font_name"] if data["font_name"] in FONTS else "Noto Sans"
    top = "window.nebula-app headerbar"
    return """
window.nebula-app { background: %(window)s; font-family: "%(font)s"; }
window.nebula-app .sidebar { background: %(side)s; }
%(top)s { background: %(header)s; min-height: %(bar)dpx; padding: 0; }
%(top)s > windowhandle > box { min-height: %(bar)dpx; padding: 0 6px; }
%(top)s button { min-height: %(circle)dpx; min-width: %(circle)dpx; padding: 0; margin: 0; }
%(top)s windowcontrols { border-spacing: 6px; }
%(top)s button.text-button { padding: 0 13px; }
%(top)s stackswitcher { border-spacing: 3px; }
%(top)s windowcontrols button { background: transparent; }
%(top)s windowcontrols button image { min-width: %(glyph)dpx; min-height: %(glyph)dpx; padding: %(pad)dpx; -gtk-icon-size: %(glyph)dpx; }
window.nebula-app notebook > header { background: %(header)s; }
""" % {"window": window, "header": header, "side": side, "font": font, "top": top, "bar": bar,
       "circle": circle, "glyph": glyph, "pad": (circle - glyph) // 2}


ACCENTS = {
    "Violet": ("#7c3aed", "#22d3ee"),
    "Ocean": ("#2563eb", "#2dd4bf"),
    "Sunset": ("#e11d48", "#f59e0b"),
    "Forest": ("#059669", "#a3e635"),
    "Rose": ("#db2777", "#a78bfa"),
    "Gold": ("#b45309", "#fbbf24"),
    "Neon": ("#c026d3", "#06b6d4"),
    "Mint": ("#0d9488", "#6ee7b7"),
}


def load_settings():
    data = copy.deepcopy(DEFAULTS)
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as fh:
            saved = json.load(fh)
        for key, default in DEFAULTS.items():
            if isinstance(saved.get(key), type(default)):
                data[key] = saved[key]
    except (OSError, ValueError, AttributeError):
        pass
    return data


def save_settings(data):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=CONFIG_DIR, suffix=".tmp")
    with os.fdopen(handle, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
    os.replace(temp, SETTINGS_FILE)


def set_setting(key, value):
    data = load_settings()
    data[key] = value
    save_settings(data)


BASE_CSS = """
window.nebula-app { background: #141129; color: #eceaff; }
window.nebula-app.csd { border-radius: 16px; }
window.nebula-app.maximized { border-radius: 0; }
window.nebula-app headerbar { background: #0e0c1e; color: #eceaff; border-bottom: 1px solid alpha(@A1, 0.55); box-shadow: none; }
window.nebula-app windowcontrols button { background: transparent; }
window.nebula-app windowcontrols button:hover { background: transparent; }
window.nebula-app windowcontrols button image { border-radius: 99px; background: rgba(255,255,255,0.09); }
window.nebula-app windowcontrols button:hover image { background: alpha(@A1, 0.75); }
window.nebula-app windowcontrols button.close:hover image { background: #e5486d; }
window.nebula-app .sidebar { background: #100d23; padding: 8px; }
window.nebula-app button { border-radius: 11px; background: rgba(255,255,255,0.07); color: #eceaff; border: none; box-shadow: none; transition: background 160ms ease; }
window.nebula-app button:hover { background: alpha(@A1, 0.40); }
window.nebula-app button.flat { background: transparent; }
window.nebula-app button.flat:hover { background: alpha(@A1, 0.35); }
window.nebula-app button.accent { background: linear-gradient(120deg, @A1, @A2); color: #ffffff; font-weight: 700; }
window.nebula-app entry { border-radius: 999px; background: rgba(255,255,255,0.08); color: #ffffff; }
window.nebula-app list, window.nebula-app flowbox, window.nebula-app textview, window.nebula-app textview text { background: transparent; color: #eceaff; }
window.nebula-app row { border-radius: 10px; padding: 4px 6px; }
window.nebula-app row:selected, window.nebula-app flowboxchild:selected { background: alpha(@A1, 0.45); border-radius: 12px; }
window.nebula-app .card { background: rgba(255,255,255,0.06); border: 1px solid alpha(@A1, 0.35); border-radius: 16px; padding: 12px; }
window.nebula-app .title { font-size: 18px; font-weight: 800; }
window.nebula-app .dim { color: #9d99c4; font-size: 12px; }
window.nebula-app switch:checked { background: @A1; }
window.nebula-app .sidebar list { background: transparent; }
window.nebula-app .sidebar row { border-radius: 12px; margin: 2px 6px; padding: 5px 8px; }
window.nebula-app .sidebar row:selected { background: alpha(@A1, 0.45); color: #ffffff; }
window.nebula-app button.subtab { border-radius: 99px; padding: 4px 10px; }
window.nebula-app button.subtab:checked { background: linear-gradient(120deg, alpha(@A1, 0.9), alpha(@A2, 0.6)); color: #ffffff; }
window.nebula-app .bigtime { font-size: 52px; font-weight: 800; }
window.nebula-app textview, window.nebula-app textview text { background: transparent; color: #eceaff; font-size: 15px; }
window.nebula-app progressbar progress { background: linear-gradient(90deg, @A1, @A2); }
window.nebula-app notebook { background: transparent; border: none; }
window.nebula-app notebook > stack { background: transparent; }
window.nebula-app notebook > header { border: none; border-bottom: 1px solid alpha(@A1, 0.35); box-shadow: none; padding: 4px 6px; }
window.nebula-app notebook > header > tabs { background: transparent; }
window.nebula-app notebook > header > tabs > tab { background: rgba(255,255,255,0.07); color: #b6b2dc; border: none; box-shadow: none; outline: none; border-radius: 11px; margin: 0 3px; padding: 2px 5px 2px 12px; min-height: 28px; }
window.nebula-app notebook > header > tabs > tab:hover { background: alpha(@A1, 0.30); }
window.nebula-app notebook > header > tabs > tab:checked { background: linear-gradient(120deg, alpha(@A1, 0.90), alpha(@A2, 0.60)); color: #ffffff; }
window.nebula-app notebook > header > tabs > tab label { color: inherit; }
window.nebula-app notebook > header > tabs > tab button { min-width: 20px; min-height: 20px; padding: 0; border-radius: 99px; }
window.nebula-app vte-terminal { padding: 8px 10px; }
window.nebula-app scale slider { background: #eceaff; }
window.nebula-app scale highlight { background: linear-gradient(90deg, @A1, @A2); }
"""


def themed(css):
    data = load_settings()
    first, second = ACCENTS.get(data["accent"], ACCENTS["Violet"])
    if data["accent"] == "Custom" and re.fullmatch(r"#[0-9a-fA-F]{6}", data["accent_custom"]):
        first = data["accent_custom"]
        second = "#%02x%02x%02x" % tuple(min(255, int(first[i:i + 2], 16) // 2 + 120) for i in (1, 3, 5))
    return css.replace("@A1", first).replace("@A2", second)


_providers = {}


def apply_css(css, key="app"):
    display = Gdk.Display.get_default()
    if key in _providers:
        Gtk.StyleContext.remove_provider_for_display(display, _providers[key])
    provider = Gtk.CssProvider()
    moving = load_settings()["animations"]
    if key == "app" and moving and not LIGHT:
        css += ("@keyframes nebula-in { from { opacity: 0; } to { opacity: 1; } }\n"
                "window.nebula-app > box, window.nebula-app > notebook { animation: nebula-in 160ms ease-out; }\n")
    if key == "app":
        css += app_css(load_settings())
        css += MENU_CSS
        if moving and not LIGHT:
            css += ("@keyframes nebula-menu { from { opacity: 0; transform: scale(0.92); } to { opacity: 1; transform: scale(1); } }\n"
                    "popover.menu-nebula > contents { animation: nebula-menu 140ms cubic-bezier(0.2, 0.9, 0.3, 1.2); }\n")
    provider.load_from_data(themed(css).encode())
    Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    _providers[key] = provider
    settings = Gtk.Settings.get_default()
    settings.set_property("gtk-application-prefer-dark-theme", True)
    settings.set_property("gtk-enable-animations", moving)
    settings.set_property("gtk-decoration-layout",
                          "close,maximize,minimize:" if load_settings()["buttons_left"] else ":minimize,maximize,close")
    data = load_settings()
    if os.path.isdir("/usr/share/icons/" + data["icon_theme"]):
        settings.set_property("gtk-icon-theme-name", data["icon_theme"])
    settings.set_property("gtk-cursor-theme-size", min(max(data["cursor_size"], 16), 64))


def run(cmd, timeout=4):
    """Output of a command, or '' if it fails or is missing."""
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False,
                             errors="replace")
    except (OSError, subprocess.SubprocessError):
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


def spawn(cmd):
    try:
        return subprocess.Popen(cmd, start_new_session=True)
    except OSError:
        return None


def background(func, *args):
    threading.Thread(target=func, args=args, daemon=True).start()


def icon(name, size=22):
    image = Gtk.Image.new_from_icon_name(name)
    image.set_pixel_size(size)
    return image


def gicon_image(gicon, size=44, fallback="application-x-executable"):
    image = Gtk.Image.new_from_gicon(gicon) if gicon else Gtk.Image.new_from_icon_name(fallback)
    image.set_pixel_size(size)
    return image


def label(text="", css=None, xalign=0.0, chars=0):
    lab = Gtk.Label(label=text, xalign=xalign)
    if css:
        lab.add_css_class(css)
    if chars:
        lab.set_max_width_chars(chars)
        lab.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
    elif len(text) > 50:
        # long sentences wrap, so they never push a window wider than the screen
        lab.set_wrap(True)
        lab.set_max_width_chars(50)
    return lab


def button(child, on_click, tooltip=None, css=None):
    btn = Gtk.Button()
    if isinstance(child, str):
        btn.set_label(child)
    else:
        btn.set_child(child)
    if tooltip:
        btn.set_tooltip_text(tooltip)
    if css:
        btn.add_css_class(css)
    btn.connect("clicked", lambda *_: on_click())
    return btn


def clear(box):
    while (child := box.get_first_child()) is not None:
        box.remove(child)


def clear_grid(grid):
    """Empty a FlowBox."""
    while (child := grid.get_child_at_index(0)) is not None:
        grid.remove(child)


def app_info(app_id):
    """The installed application with this id, or None."""
    for candidate in (app_id, app_id.lower()):
        try:
            info = Gio.DesktopAppInfo.new(candidate + ".desktop")
        except TypeError:
            info = None
        if info:
            return info
    return None


def launch_info(info):
    try:
        info.launch([], None)
    except GLib.Error:
        pass


MENU_CSS = """
popover.menu-nebula > contents, popover.menu > contents {
  background: #17132e; color: #eceaff; padding: 6px; border-radius: 16px;
  border: 1px solid alpha(@A1, 0.65); box-shadow: 0 8px 22px rgba(0,0,0,0.45);
}
popover.menu-nebula button { background: transparent; color: #eceaff; border: none; box-shadow: none; border-radius: 10px; padding: 7px 14px 7px 10px; min-height: 0; }
popover.menu-nebula button:hover { background: linear-gradient(90deg, alpha(@A1, 0.85), alpha(@A2, 0.55)); color: #ffffff; }
popover.menu-nebula button.danger { background: transparent; color: #fda4af; }
popover.menu-nebula button.danger:hover { background: #e5486d; color: #ffffff; }
popover.menu-nebula separator { background: alpha(@A1, 0.35); margin: 3px 8px; min-height: 1px; }
popover.menu modelbutton { border-radius: 10px; padding: 6px 12px; }
popover.menu modelbutton:hover { background: alpha(@A1, 0.55); }

window.nebula-app dropdown > button, window.nebula-app colorbutton > button {
  background: #221d40; border: 1px solid alpha(@A1, 0.55); border-radius: 12px; padding: 6px 12px; min-height: 22px;
}
window.nebula-app dropdown > button:hover, window.nebula-app dropdown > button:checked { background: #2c2554; border-color: @A2; }
window.nebula-app popover > arrow { background: transparent; border: none; min-width: 0; min-height: 0; }
window.nebula-app popover:not(.menu-nebula):not(.menu) > contents {
  background: #17132e; color: #eceaff; padding: 6px; border-radius: 14px;
  border: 1px solid alpha(@A1, 0.65); box-shadow: 0 4px 12px rgba(0,0,0,0.4);
}
window.nebula-app popover listview { background: transparent; color: #eceaff; }
window.nebula-app popover listview > row { border-radius: 9px; padding: 8px 12px; margin: 1px 0; min-height: 0; }
window.nebula-app popover listview > row:hover { background: alpha(@A1, 0.35); }
window.nebula-app popover listview > row:selected { background: alpha(@A1, 0.65); color: #ffffff; }
window.nebula-app popover entry { margin-bottom: 6px; border-radius: 10px; }
window.nebula-app entry { border: 1px solid alpha(@A1, 0.45); padding: 4px 12px; box-shadow: none; }
window.nebula-app entry:focus-within { border-color: @A2; outline: none; }
window.nebula-app switch { background: #2b2650; border-radius: 99px; }
window.nebula-app switch:checked { background: @A1; }
window.nebula-app switch > slider { background: #ffffff; border-radius: 99px; box-shadow: none; }
window.nebula-app scale > trough { background: #2b2650; border-radius: 99px; min-height: 6px; }
window.nebula-app scale > trough > highlight { background: linear-gradient(90deg, @A1, @A2); border-radius: 99px; }
window.nebula-app scale > trough > slider { background: #ffffff; min-width: 16px; min-height: 16px; box-shadow: none; }
window.nebula-app scrollbar { background: transparent; border: none; }
window.nebula-app scrollbar slider { background: alpha(@A1, 0.55); border-radius: 99px; min-width: 5px; min-height: 5px; }
tooltip { background: #17132e; color: #eceaff; border: 1px solid alpha(@A1, 0.65); border-radius: 10px; box-shadow: none; }
"""

MENU_ICONS = (
    ("open terminal", "utilities-terminal-symbolic"), ("open files", "system-file-manager-symbolic"),
    ("open with", "application-x-executable-symbolic"), ("open", "document-open-symbolic"),
    ("new folder", "folder-new-symbolic"), ("new text", "document-new-symbolic"),
    ("copy", "edit-copy-symbolic"), ("cut", "edit-cut-symbolic"), ("paste", "edit-paste-symbolic"),
    ("rename", "document-edit-symbolic"), ("move to trash", "user-trash-symbolic"),
    ("empty trash", "user-trash-symbolic"), ("delete", "edit-delete-symbolic"),
    ("remove", "list-remove-symbolic"), ("restore", "edit-undo-symbolic"),
    ("properties", "dialog-information-symbolic"), ("compress", "package-x-generic-symbolic"),
    ("extract", "package-x-generic-symbolic"), ("unpin", "view-pin-symbolic"), ("pin", "view-pin-symbolic"),
    ("add to desktop", "user-desktop-symbolic"), ("add to folder", "folder-symbolic"),
    ("move to", "folder-symbolic"), ("change wallpaper", "preferences-desktop-wallpaper-symbolic"),
    ("settings", "preferences-system-symbolic"), ("taskbar settings", "preferences-system-symbolic"),
    ("show hidden", "view-reveal-symbolic"), ("hide hidden", "view-conceal-symbolic"),
    ("close", "window-close-symbolic"),
)


def menu_icon(text):
    lower = text.lstrip("* ").lower()
    return next((name for start, name in MENU_ICONS if lower.startswith(start)), "")


def popup_menu(widget, items, x=None, y=None):
    """A right-click menu. items is a list of (text, callback)."""
    pop = Gtk.Popover()
    pop.add_css_class("menu-nebula")
    pop.set_parent(widget)
    pop.set_has_arrow(False)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
    box.set_size_request(190, -1)
    for text, func in items:
        def chosen(f=func):
            pop.popdown()
            f()
        danger = text.startswith(("Move to Trash", "Delete", "Empty Trash"))
        if danger and box.get_first_child():
            box.append(Gtk.Separator())
        row = Gtk.Box(spacing=10)
        image = icon(menu_icon(text), 16) if menu_icon(text) else Gtk.Box()
        image.set_size_request(16, -1)
        row.append(image)
        row.append(label(text))
        btn = button(row, chosen)
        if danger:
            btn.add_css_class("danger")
        box.append(btn)
    pop.set_child(box)
    if x is not None:
        rect = Gdk.Rectangle()
        rect.x, rect.y, rect.width, rect.height = int(x), int(y), 1, 1
        pop.set_pointing_to(rect)
    # a tooltip would cover the menu, so hide it while the menu is open
    tip = widget.get_has_tooltip()
    widget.set_has_tooltip(False)

    def closed(p):
        widget.set_has_tooltip(tip)
        GLib.idle_add(p.unparent)
    pop.connect("closed", closed)
    pop.popup()
    return pop


def on_right_click(widget, func):
    gesture = Gtk.GestureClick(button=3)

    def pressed(g, _n, x, y):
        g.set_state(Gtk.EventSequenceState.CLAIMED)
        func(x, y)

    gesture.connect("pressed", pressed)
    widget.add_controller(gesture)


def ask(parent, title, body, on_yes, default=None):
    """Confirm dialog; with default text it asks for a name and passes it to on_yes."""
    win = Gtk.Window(modal=True, title=title, resizable=False)
    win.add_css_class("nebula-app")
    if isinstance(parent, Gtk.Window):
        win.set_transient_for(parent)
    else:
        win.set_application(parent)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
    for side in ("top", "bottom", "start", "end"):
        getattr(box, "set_margin_" + side)(18)
    text = label(body, chars=48)
    text.set_wrap(True)
    box.append(text)
    entry = None
    if default is not None:
        entry = Gtk.Entry(text=default)
        box.append(entry)

    def accept():
        value = entry.get_text().strip() if entry else None
        if entry and not valid_name(value):
            return
        win.destroy()
        if entry:
            on_yes(value)
        else:
            on_yes()

    row = Gtk.Box(spacing=8, halign=Gtk.Align.END)
    row.append(button("Cancel", win.destroy))
    row.append(button("OK", accept, css="accent"))
    box.append(row)
    if entry:
        entry.connect("activate", lambda *_: accept())
    win.set_child(box)
    win.present()


def valid_name(name):
    return bool(name) and "/" not in name and name not in (".", "..") and len(name.encode()) < 255


def free_path(folder, name):
    """A path in folder that does not exist yet, so nothing is ever overwritten."""
    stem, ext = os.path.splitext(name)
    path = os.path.join(folder, name)
    number = 2
    while os.path.lexists(path):
        path = os.path.join(folder, "%s (%d)%s" % (stem, number, ext))
        number += 1
    return path


def trash(path):
    try:
        Gio.File.new_for_path(path).trash(None)
        return ""
    except GLib.Error as err:
        return err.message


def file_gicon(path):
    if os.path.isdir(path):
        return Gio.ThemedIcon.new("folder")
    content_type, _ = Gio.content_type_guess(path, None)
    return Gio.content_type_get_icon(content_type)


def open_path(path):
    """Open a file or folder with the right application."""
    if os.path.isdir(path):
        spawn(["nebula-files", path])
    elif path.endswith(".desktop"):
        try:
            info = Gio.DesktopAppInfo.new_from_filename(path)
        except TypeError:
            info = None
        if info:
            launch_info(info)
    else:
        spawn(["xdg-open", path])



def human_size(size):
    for unit in ("bytes", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return ("%d %s" if unit == "bytes" else "%.1f %s") % (size, unit)
        size /= 1024


def dialog(parent, title, child):
    """A small themed window on top of parent."""
    win = Gtk.Window(modal=True, title=title, transient_for=parent, resizable=False)
    win.add_css_class("nebula-app")
    for side in ("top", "bottom", "start", "end"):
        getattr(child, "set_margin_" + side)(18)
    win.set_child(child)
    win.present()
    return win


PACKAGE_RE = re.compile(r"^[a-z0-9][a-z0-9+.-]+$")
