#!/usr/bin/env python3
"""Adds two optional pages to the Calamares installer: extra apps and extra desktops.

Safe by design: if anything looks different from what we expect, the original
settings are restored and the installer is left exactly as it was.
"""
import glob
import os
import shutil
import sys

import yaml

CAL = os.environ.get("NEBULA_CALAMARES_DIR", "/etc/calamares")
SETTINGS = os.path.join(CAL, "settings.conf")
MODULES = os.path.join(CAL, "modules")
CHECK_MODULE = os.environ.get("NEBULA_SKIP_MODULE_CHECK") != "1"

# (id, name, description, packages, ticked by default)
APPS = [
    ("vlc", "VLC media player", "Plays almost any video or music file", ["vlc"], True),
    ("libreoffice", "LibreOffice", "Documents, spreadsheets and presentations", ["libreoffice"], False),
    ("gimp", "GIMP", "Photo editing", ["gimp"], False),
    ("thunderbird", "Thunderbird", "Email", ["thunderbird"], False),
    ("inkscape", "Inkscape", "Vector drawing", ["inkscape"], False),
    ("krita", "Krita", "Digital painting", ["krita"], False),
    ("kdenlive", "Kdenlive", "Video editing", ["kdenlive"], False),
    ("obs", "OBS Studio", "Recording and streaming", ["obs-studio"], False),
    ("audacity", "Audacity", "Audio recording and editing", ["audacity"], False),
    ("chromium", "Chromium", "Another web browser", ["chromium"], False),
    ("keepassxc", "KeePassXC", "Password manager", ["keepassxc"], False),
    ("qbittorrent", "qBittorrent", "Downloads", ["qbittorrent"], False),
    ("devtools", "Developer tools", "Git, compiler and Python tools",
     ["git", "build-essential", "python3-pip"], False),
]

DESKTOPS = [
    ("nebula", "Nebula DE (default)", "Our own desktop: taskbar, start menu, window animations, music and live system monitor", ["kde-plasma-desktop"], True),
    ("kde", "KDE Plasma", "The NebulaOS default desktop", ["kde-plasma-desktop"], False),
    ("gnome", "GNOME", "A clean, modern desktop", ["gnome-core"], False),
    ("xfce", "XFCE", "Light and fast", ["task-xfce-desktop"], False),
    ("cinnamon", "Cinnamon", "Familiar, traditional layout", ["task-cinnamon-desktop"], False),
    ("mate", "MATE", "Classic desktop", ["task-mate-desktop"], False),
    ("lxqt", "LXQt", "Very light on resources", ["task-lxqt-desktop"], False),
]


def chooser_conf(instance_id, step_label, items):
    return {
        "id": instance_id,
        "mode": "optionalmultiple",
        "method": "packages",
        "labels": {"step": step_label},
        "items": [
            {
                "id": item[0],
                "name": item[1],
                "description": item[2],
                "packages": list(item[3]),
                "selected": bool(item[4]),
            }
            for item in items
        ],
    }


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
    created = []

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

        wanted = ["packagechooser@apps", "packagechooser@desktops"]
        show = show_blocks[0]["show"]
        if not any(name in show for name in wanted):
            insert_before(show, ["summary"], wanted)

        all_exec = [name for b in exec_blocks for name in b["exec"]]
        if "packages" not in all_exec:
            target = None
            for block in exec_blocks:
                if "removeuser" in block["exec"] or "umount" in block["exec"]:
                    target = block["exec"]
                    break
            if target is None:
                target = exec_blocks[-1]["exec"]
            insert_before(target, ["removeuser", "umount"], ["packages"])

        instances = data.get("instances")
        if not isinstance(instances, list):
            instances = []
        known = {i.get("id") for i in instances if isinstance(i, dict)}
        for inst_id, conf in (("apps", "packagechooser_apps.conf"),
                              ("desktops", "packagechooser_desktops.conf")):
            if inst_id not in known:
                instances.append({"id": inst_id, "module": "packagechooser", "config": conf})
        data["instances"] = instances

        os.makedirs(MODULES, exist_ok=True)
        apps_path = os.path.join(MODULES, "packagechooser_apps.conf")
        desk_path = os.path.join(MODULES, "packagechooser_desktops.conf")
        dump_yaml(apps_path, chooser_conf("apps", "Extra apps", APPS))
        dump_yaml(desk_path, chooser_conf("desktops", "Extra desktops", DESKTOPS))
        created += [apps_path, desk_path]

        packages_path = os.path.join(MODULES, "packages.conf")
        if os.path.isfile(packages_path):
            with open(packages_path, "r", encoding="utf-8") as fh:
                pk = yaml.safe_load(fh) or {}
            if not isinstance(pk, dict):
                raise ValueError("unexpected packages.conf layout")
            shutil.copy2(packages_path, packages_path + ".nebulaos-orig")
        else:
            pk = {"backend": "apt"}
            created.append(packages_path)
        pk["update_db"] = True
        pk["skip_if_no_internet"] = True
        dump_yaml(packages_path, pk)

        dump_yaml(SETTINGS, data)

        # Read everything back to be sure it is valid
        with open(SETTINGS, "r", encoding="utf-8") as fh:
            check = yaml.safe_load(fh)
        text = yaml.safe_dump(check)
        for name in wanted:
            if name not in text:
                raise ValueError("verification failed for " + name)
        for path in (apps_path, desk_path, packages_path):
            with open(path, "r", encoding="utf-8") as fh:
                yaml.safe_load(fh)

        print("Added 'Extra apps' and 'Extra desktops' pages to the installer")
        return 0

    except Exception as err:  # restore everything on any problem
        print("WARNING: could not add installer pages (" + str(err) + "); restoring the original")
        shutil.copy2(backup, SETTINGS)
        for path in created:
            try:
                os.remove(path)
            except OSError:
                pass
        orig_packages = os.path.join(MODULES, "packages.conf.nebulaos-orig")
        if os.path.isfile(orig_packages):
            shutil.copy2(orig_packages, os.path.join(MODULES, "packages.conf"))
        return 0


if __name__ == "__main__":
    sys.exit(main())
