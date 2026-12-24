#!/usr/bin/env python3
"""Adds NebulaOS pages to the installer: look, layout, more desktops and extra apps.

Safe by design: if anything looks different from what we expect, the original
settings are restored and the installer is left exactly as it was.
"""
import glob
import json
import os
import shutil
import subprocess
import sys

import cairo
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nebula_extras as extras  # noqa: E402

CAL = os.environ.get("NEBULA_CALAMARES_DIR", "/etc/calamares")
SETTINGS = os.path.join(CAL, "settings.conf")
MODULES = os.path.join(CAL, "modules")
CHECK_MODULE = os.environ.get("NEBULA_SKIP_MODULE_CHECK") != "1"

# (id, name, description, packages)
APPS = [
    ("vlc", "VLC media player", "Plays almost any video or music file", ["vlc"]),
    ("libreoffice", "LibreOffice", "Documents, spreadsheets and presentations", ["libreoffice"]),
    ("gimp", "GIMP", "Photo editing", ["gimp"]),
    ("krita", "Krita", "Digital painting", ["krita"]),
    ("inkscape", "Inkscape", "Vector drawing", ["inkscape"]),
    ("darktable", "darktable", "Camera photo developing", ["darktable"]),
    ("blender", "Blender", "3D modelling and animation", ["blender"]),
    ("freecad", "FreeCAD", "3D design for real objects", ["freecad"]),
    ("kdenlive", "Kdenlive", "Video editing", ["kdenlive"]),
    ("shotcut", "Shotcut", "A simple video editor", ["shotcut"]),
    ("handbrake", "HandBrake", "Convert videos", ["handbrake"]),
    ("obs", "OBS Studio", "Recording and streaming", ["obs-studio"]),
    ("audacity", "Audacity", "Audio recording and editing", ["audacity"]),
    ("mpv", "mpv", "A small fast video player", ["mpv"]),
    ("rhythmbox", "Rhythmbox", "Music library", ["rhythmbox"]),
    ("thunderbird", "Thunderbird", "Email", ["thunderbird"]),
    ("telegram", "Telegram", "Chat", ["telegram-desktop"]),
    ("chromium", "Chromium", "Another web browser", ["chromium"]),
    ("keepassxc", "KeePassXC", "Password manager", ["keepassxc"]),
    ("qbittorrent", "qBittorrent", "Downloads", ["qbittorrent"]),
    ("filezilla", "FileZilla", "Send files to servers", ["filezilla"]),
    ("remmina", "Remmina", "Remote desktop", ["remmina"]),
    ("flameshot", "Flameshot", "Screenshots with notes", ["flameshot"]),
    ("virtmanager", "Virtual Machine Manager", "Run other systems in a window", ["virt-manager"]),
    ("wine", "Wine", "Run some Windows programs", ["wine"]),
    ("devtools", "Developer tools", "Git, compiler and Python tools", ["git", "build-essential", "python3-pip"]),
    ("supertuxkart", "SuperTuxKart", "Kart racing game", ["supertuxkart"]),
    ("luanti", "Luanti", "Block building game", ["luanti"]),
    ("zeroad", "0 A.D.", "Ancient history strategy game", ["0ad"]),
    ("chess", "Chess", "Play chess", ["gnome-chess"]),
    ("cards", "Solitaire", "Card games", ["aisleriot"]),
    ("mines", "Mines", "Find the mines", ["gnome-mines"]),
    ("vim", "Vim", "A text editor for the terminal", ["vim"]),
    ("geany", "Geany", "A light code editor", ["geany"]),
    ("htop", "htop", "See what your computer is doing", ["htop"]),
    ("gparted", "GParted", "Manage disks", ["gparted"]),
    ("evince", "Document viewer", "Read PDF files", ["evince"]),
    ("shotwell", "Shotwell", "Sort your photos", ["shotwell"]),
    ("lmms", "LMMS", "Make music", ["lmms"]),
    ("musescore", "MuseScore", "Write sheet music", ["musescore3"]),
    ("scribus", "Scribus", "Posters and magazines", ["scribus"]),
    ("stellarium", "Stellarium", "Explore the night sky", ["stellarium"]),
    ("tuxpaint", "Tux Paint", "Drawing for kids", ["tuxpaint"]),
    ("transmission", "Transmission", "A simple downloader", ["transmission-gtk"]),
]

# Nebula DE is always installed; these are extra choices at the login screen
DESKTOPS = [
    ("kde", "KDE Plasma", "Full featured and very adjustable", ["kde-plasma-desktop"]),
    ("gnome", "GNOME", "Clean and simple with big touches", ["gnome-core"]),
    ("xfce", "Xfce", "Light, classic and quick. Great in a VM", ["xfce4", "xfce4-goodies"]),
    ("cinnamon", "Cinnamon", "Traditional layout with a start menu", ["cinnamon-core"]),
    ("mate", "MATE", "Old school and light", ["mate-desktop-environment-core"]),
    ("lxqt", "LXQt", "Very light, good for old computers", ["lxqt-core"]),
    ("budgie", "Budgie", "Tidy and modern", ["budgie-desktop"]),
    ("enlightenment", "Enlightenment", "Unusual and flashy", ["enlightenment"]),
    ("sway", "Sway", "Keyboard driven tiling", ["sway", "foot", "wofi"]),
    ("i3", "i3", "Classic tiling window manager", ["i3"]),
    ("hyprland", "Hyprland", "Animated tiling. Needs 3D acceleration, so it may not run in a VM",
     ["hyprland", "kitty", "wofi"]),
]
BACKPORTS = {"hyprland"}

GAMING = [
    ("steam", "Steam", "The big game store. A large download", ["steam-installer"]),
    ("lutris", "Lutris", "One launcher for all your games", ["lutris"]),
    ("gamemode", "GameMode", "Gives games more speed", ["gamemode"]),
    ("mangohud", "MangoHud", "Shows frame rate in games", ["mangohud"]),
    ("retroarch", "RetroArch", "Old console games", ["retroarch"]),
    ("gamepad", "Controller tester", "Check your gamepad works", ["jstest-gtk"]),
    ("vulkan", "Vulkan extras", "Graphics support many games need", ["mesa-vulkan-drivers", "vulkan-tools"]),
]
FEATURES = [
    ("firewall", "Firewall", "Blocks unwanted connections", ["ufw"]),
    ("codecs", "Media codecs", "Play more kinds of video and music", ["ffmpeg", "gstreamer1.0-libav",
                                                                      "gstreamer1.0-plugins-ugly"]),
    ("zram", "Memory booster", "Compresses memory. Good with 4 GB or less", ["zram-tools"]),
    ("flathub", "Flathub apps", "Thousands more apps through Flatpak", ["flatpak"]),
    ("backup", "System snapshots", "Go back if something breaks (Timeshift)", ["timeshift"]),
    ("fonts", "More fonts", "Emoji and world languages", ["fonts-noto-color-emoji", "fonts-noto-cjk"]),
    ("printing", "Printing and scanning", "Drivers and a scanner app", ["cups", "printer-driver-all", "simple-scan"]),
    ("ssh", "Remote login (SSH)", "Log in from another computer. Only if you need it", ["openssh-server"]),
]
I386 = {"steam"}
# run after installing, inside the new system
POST = {
    "firewall": [["sed", "-i", "s/^ENABLED=.*/ENABLED=yes/", "/etc/ufw/ufw.conf"], ["systemctl", "enable", "ufw"]],
    "flathub": [["flatpak", "remote-add", "--if-not-exists", "flathub",
                 "https://dl.flathub.org/repo/flathub.flatpakrepo"]],
}

# id, name, description, settings applied at first login
LOOKS = [
    ("deep-space", "Deep space", "Violet and blue clouds", "Deep space"),
    ("aurora", "Aurora", "Green northern lights", "Aurora"),
    ("ember", "Ember", "Warm reds and orange", "Ember"),
    ("cotton-candy", "Cotton candy", "Pink and soft blue", "Cotton candy"),
    ("deep-sea", "Deep sea", "Calm blues", "Deep sea"),
    ("golden-hour", "Golden hour", "Gold and amber", "Golden hour"),
    ("synthwave", "Synthwave", "Neon pink and cyan", "Synthwave"),
    ("mint", "Mint", "Fresh green and teal", "Mint"),
]
LAYOUTS = [
    ("classic", "Classic", "Taskbar at the bottom, clock and note on the desktop",
     {"bar_position": "Bottom", "buttons_left": False, "pet": True, "widgets": True}),
    ("top", "Top bar", "Taskbar across the top",
     {"bar_position": "Top", "buttons_left": False, "pet": True, "widgets": True}),
    ("lefty", "Lefty", "Top taskbar with window buttons on the left",
     {"bar_position": "Top", "buttons_left": True, "pet": True, "widgets": True}),
    ("calm", "Calm", "A clean desktop: no pet and no widgets",
     {"bar_position": "Bottom", "buttons_left": False, "pet": False, "widgets": False}),
]

DATA = os.environ.get("NEBULA_DATA_DIR", "/etc/nebulaos")
IMAGES = os.path.join(CAL, "images")
JOB_SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calamares-job.py")
PAGES = ["look", "layout", "desktops", "apps", "gaming", "features"]


def available(package):
    """False only when apt knows other packages but not this one."""
    def candidate(name):
        try:
            out = subprocess.run(["apt-cache", "policy", name], capture_output=True, text=True, timeout=60).stdout
        except (OSError, subprocess.SubprocessError):
            return False
        return "Candidate:" in out and "Candidate: (none)" not in out

    if not candidate("python3"):  # no package lists here, so nothing can be checked
        return True
    return candidate(package)


def filtered(items):
    keep = []
    for item in items:
        missing = [] if item[0] in BACKPORTS | I386 else [p for p in item[3] if not available(p)]
        if missing:
            print("WARNING: leaving " + item[1] + " out of the installer, unknown package: " + ", ".join(missing))
        else:
            keep.append(item)
    return keep


# ---- little preview pictures for the installer pages ----
def card(path, title, subtitle, colour):
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 640, 360)
    cr = cairo.Context(surface)
    back = cairo.LinearGradient(0, 0, 640, 360)
    back.add_color_stop_rgb(0, *colour)
    back.add_color_stop_rgb(1, 0.05, 0.04, 0.13)
    cr.set_source(back)
    cr.paint()
    cr.select_font_face("sans-serif", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    for text, size, y in ((title, 52, 180), (subtitle, 20, 228)):
        cr.set_font_size(size)
        while cr.text_extents(text).width > 590 and size > 10:
            size -= 1
            cr.set_font_size(size)
        cr.set_source_rgb(1, 1, 1)
        cr.move_to(320 - cr.text_extents(text).width / 2, y)
        cr.show_text(text)
    surface.write_to_png(path)


def layout_preview(path, settings):
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 640, 360)
    cr = cairo.Context(surface)
    back = cairo.LinearGradient(0, 0, 640, 360)
    back.add_color_stop_rgb(0, 0.18, 0.10, 0.40)
    back.add_color_stop_rgb(1, 0.04, 0.03, 0.12)
    cr.set_source(back)
    cr.paint()

    def box(x, y, w, h, rgba):
        cr.set_source_rgba(*rgba)
        cr.rectangle(x, y, w, h)
        cr.fill()

    top = settings["bar_position"] == "Top"
    bar_y = 10 if top else 314
    box(12, bar_y, 616, 36, (0.08, 0.07, 0.18, 1))
    box(22, bar_y + 7, 62, 22, (0.49, 0.23, 0.93, 1))
    for n in range(4):
        box(100 + n * 34, bar_y + 7, 22, 22, (0.75, 0.72, 0.95, 0.8))
    if settings["pet"]:
        box(500, bar_y + 9, 34, 18, (0.77, 0.71, 0.99, 1))
    window_y = 80 if top else 50
    box(170, window_y, 300, 200, (0.11, 0.10, 0.22, 1))
    box(170, window_y, 300, 30, (0.20, 0.14, 0.40, 1))
    for n, colour in enumerate(((0.9, 0.3, 0.4, 1), (0.95, 0.7, 0.2, 1), (0.2, 0.8, 0.5, 1))):
        x = 182 + n * 20 if settings["buttons_left"] else 446 - n * 20
        box(x, window_y + 9, 12, 12, colour)
    if settings["widgets"]:
        box(492, window_y, 134, 62, (1, 1, 1, 0.13))
        box(492, window_y + 74, 134, 92, (1, 0.9, 0.5, 0.16))
    surface.write_to_png(path)


def draw_images(desktops, apps, gaming, features):
    os.makedirs(IMAGES, exist_ok=True)
    for ident, _name, _text, vibe in LOOKS:
        sky = extras.make_sky(extras.VIBES[vibe][0], seed=2026, out=os.path.join(IMAGES, "full.png"))
        big = cairo.ImageSurface.create_from_png(sky)
        small = cairo.ImageSurface(cairo.FORMAT_RGB24, 640, 360)
        cr = cairo.Context(small)
        cr.scale(1 / 3, 1 / 3)
        cr.set_source_surface(big, 0, 0)
        cr.paint()
        small.write_to_png(os.path.join(IMAGES, "look-" + ident + ".png"))
        os.remove(sky)
    for ident, _name, _text, settings in LAYOUTS:
        layout_preview(os.path.join(IMAGES, "layout-" + ident + ".png"), settings)
    for prefix, items, colour in (("desktop-", desktops, (0.29, 0.16, 0.62)), ("app-", apps, (0.06, 0.35, 0.55)),
                                  ("game-", gaming, (0.55, 0.12, 0.40)), ("feature-", features, (0.05, 0.42, 0.33))):
        for ident, name, text, _packages in items:
            card(os.path.join(IMAGES, prefix + ident + ".png"), name, text, colour)
    card(os.path.join(IMAGES, "desktop-intro.png"), "Nebula DE is included", "Add more desktops if you like", (0.29, 0.16, 0.62))
    card(os.path.join(IMAGES, "game-intro.png"), "Gaming", "Optional tools for playing games", (0.55, 0.12, 0.40))
    card(os.path.join(IMAGES, "feature-intro.png"), "Extras", "Handy features to switch on", (0.05, 0.42, 0.33))
    card(os.path.join(IMAGES, "app-intro.png"), "Pick your apps", "Or get them later in the App Store", (0.06, 0.35, 0.55))


def chooser_conf(instance_id, step_label, mode, items, prefix, default=""):
    intro = []
    if mode == "optionalmultiple":
        intro = [{"id": "", "name": "About this page",
                  "description": "Click as many as you like, click again to untick. "
                                 "They are downloaded while installing, so you need internet.",
                  "screenshot": os.path.join(IMAGES, prefix + "intro.png")}]
    conf = {
        "id": instance_id,
        "mode": mode,
        "method": "legacy",
        "labels": {"step": step_label},
        "items": intro + [
            {
                "id": item[0],
                "name": item[1],
                "description": item[2],
                "screenshot": os.path.join(IMAGES, prefix + item[0] + ".png"),
            }
            for item in items
        ],
    }
    if default:
        conf["default"] = default
    return conf


def dump_yaml(path, data):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("---\n")
        yaml.safe_dump(data, fh, sort_keys=False, allow_unicode=True, default_flow_style=False)


def chooser_module_exists():
    patterns = [
        "/usr/lib/calamares/modules/packagechooser",
        "/usr/lib/*/calamares/modules/packagechooser",
        "/usr/local/lib/calamares/modules/packagechooser",
    ]
    return any(glob.glob(p) for p in patterns)


def insert_before(items, anchor_names, new_names):
    """Insert new_names before the first anchor found, otherwise at the end."""
    for anchor in anchor_names:
        if anchor in items:
            index = items.index(anchor)
            for offset, name in enumerate(new_names):
                items.insert(index + offset, name)
            return
    items.extend(new_names)


def main():
    if not os.path.isfile(SETTINGS):
        print("Calamares settings.conf not found, leaving the installer alone")
        return 0
    if CHECK_MODULE and not chooser_module_exists():
        print("Calamares packagechooser module not found, leaving the installer alone")
        return 0

    backup = SETTINGS + ".nebulaos-orig"
    shutil.copy2(SETTINGS, backup)

    try:
        with open(SETTINGS, "r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        if not isinstance(data, dict) or not isinstance(data.get("sequence"), list):
            raise ValueError("unexpected settings.conf layout")

        sequence = data["sequence"]
        show_blocks = [b for b in sequence if isinstance(b, dict) and isinstance(b.get("show"), list)]
        exec_blocks = [b for b in sequence if isinstance(b, dict) and isinstance(b.get("exec"), list)]
        if not show_blocks or not exec_blocks:
            raise ValueError("no show/exec blocks in the sequence")

        desktops, apps = filtered(DESKTOPS), filtered(APPS)
        gaming, features = filtered(GAMING), filtered(FEATURES)
        os.makedirs(MODULES, exist_ok=True)
        os.makedirs(DATA, exist_ok=True)
        draw_images(desktops, apps, gaming, features)

        with open(os.path.join(DATA, "extras.json"), "w", encoding="utf-8") as fh:
            json.dump({
                "desktops": {d[0]: d[3] for d in desktops},
                "apps": {a[0]: a[3] for a in apps},
                "gaming": {g[0]: g[3] for g in gaming},
                "features": {f[0]: f[3] for f in features},
                "i386": sorted(I386),
                "post": POST,
                "backports": sorted(BACKPORTS),
                "looks": {look[0]: look[3] for look in LOOKS},
                "layouts": {layout[0]: layout[3] for layout in LAYOUTS},
            }, fh, indent=2)

        pages = {
            "look": chooser_conf("look", "Your look", "required", LOOKS, "look-", "deep-space"),
            "layout": chooser_conf("layout", "Layout", "required", LAYOUTS, "layout-", "classic"),
            "desktops": chooser_conf("desktops", "More desktops", "optionalmultiple", desktops, "desktop-"),
            "apps": chooser_conf("apps", "Extra apps", "optionalmultiple", apps, "app-"),
            "gaming": chooser_conf("gaming", "Gaming", "optionalmultiple", gaming, "game-"),
            "features": chooser_conf("features", "Features", "optionalmultiple", features, "feature-"),
        }
        for name, page in pages.items():
            dump_yaml(os.path.join(MODULES, "packagechooser_" + name + ".conf"), page)

        job = os.path.join(CAL, "nebula-modules", "nebulaextras")
        os.makedirs(job, exist_ok=True)
        dump_yaml(os.path.join(job, "module.desc"), {
            "type": "job", "name": "nebulaextras", "interface": "python",
            "script": "main.py", "noconfig": True,
        })
        shutil.copy2(JOB_SOURCE, os.path.join(job, "main.py"))
        search = data.get("modules-search") or ["local"]
        folder = os.path.join(CAL, "nebula-modules")
        data["modules-search"] = search + [folder] if folder not in search else search

        show = show_blocks[0]["show"]
        wanted = ["packagechooser@" + name for name in PAGES]
        insert_before(show, ["summary"], [name for name in wanted if name not in show])

        all_exec = [name for b in exec_blocks for name in b["exec"]]
        if "nebulaextras" not in all_exec:
            target = next((b["exec"] for b in exec_blocks if "umount" in b["exec"]), exec_blocks[-1]["exec"])
            insert_before(target, ["umount"], ["nebulaextras"])

        instances = data.get("instances")
        if not isinstance(instances, list):
            instances = []
        known = {(i.get("module"), i.get("id")) for i in instances if isinstance(i, dict)}
        for module, ident in [("packagechooser", name) for name in PAGES]:
            if (module, ident) not in known:
                instances.append({"id": ident, "module": module, "config": module + "_" + ident + ".conf"})
        data["instances"] = instances
        dump_yaml(SETTINGS, data)

        # Read everything back to be sure it is valid
        with open(SETTINGS, "r", encoding="utf-8") as fh:
            text = yaml.safe_dump(yaml.safe_load(fh))
        for name in wanted + ["nebulaextras"]:
            if name not in text:
                raise ValueError("verification failed for " + name)

        print("Added the look, layout, desktop and app pages to the installer")
        return 0

    except Exception as err:  # restore the sequence on any problem
        print("WARNING: could not add installer pages (" + str(err) + "); restoring the original")
        shutil.copy2(backup, SETTINGS)
        return 0


if __name__ == "__main__":
    sys.exit(main())
