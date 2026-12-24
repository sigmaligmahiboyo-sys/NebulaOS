#!/usr/bin/env python3
"""Sanity-check the NebulaOS project before spending 40 minutes on a build."""
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent

REQUIRED = [
    "config/includes.chroot/usr/local/lib/nebulaos/nebula_desk.py",
    "config/includes.chroot/usr/local/lib/nebulaos/calamares-job.py",
    "config/includes.chroot/usr/local/lib/nebulaos/install-extras.py",
    "config/includes.chroot/usr/local/bin/nebulaos-firstrun",
    "config/includes.chroot/usr/local/bin/nebula-stars",
    "config/includes.chroot/etc/calamares/branding/nebulaos/branding.desc",
    "config/includes.chroot/etc/calamares/branding/nebulaos/stylesheet.qss",
    "config/includes.chroot/etc/calamares/branding/nebulaos/show.qml",
    "config/includes.chroot/etc/calamares/branding/nebulaos/welcome.svg",
    "config/includes.chroot/etc/calamares/branding/nebulaos/logo.svg",
    "config/includes.chroot/usr/local/lib/nebulaos/nebula_extras.py",
    "config/includes.chroot/usr/local/bin/nebulaos-wmconfig",
    "config/includes.chroot/usr/local/lib/nebulaos/nebula_windows.py",
    "config/includes.chroot/usr/local/bin/nebulaos-autores",
    "config/includes.chroot/usr/share/glib-2.0/schemas/99_nebulaos.gschema.override",
    "config/includes.chroot/etc/lightdm/lightdm.conf.d/50-nebulaos.conf",
    "config/includes.chroot/etc/lightdm/lightdm-gtk-greeter.conf.d/99-nebulaos.conf",
    "config/includes.chroot/usr/local/bin/nebulaos-idle",
    "build.sh",
    ".github/workflows/build-iso.yml",
    "config/package-lists/nebulaos.list.chroot",
    "config/hooks/live/0100-nebulaos-setup.hook.chroot",
    "config/hooks/live/0200-nebulaos-branding.hook.chroot",
    "config/hooks/live/0300-nebulaos-finish.hook.chroot",
    "config/hooks/live/0300-nebulaos-brand-binary.hook.binary",
    "config/hooks/live/0400-nebulaos-installer-pages.hook.chroot",
    "config/includes.chroot/etc/xdg/autostart/nebulaos-welcome.desktop",
    "config/includes.chroot/usr/share/applications/nebulaos-welcome.desktop",
    "config/includes.chroot/usr/local/bin/nebulaos-welcome",
    "config/includes.chroot/usr/share/plymouth/themes/nebulaos/nebulaos.plymouth",
    "config/includes.chroot/usr/share/plymouth/themes/nebulaos/nebulaos.script",
    "config/includes.chroot/etc/default/grub.d/nebulaos.cfg",
    "config/includes.chroot/usr/share/grub/themes/nebulaos/theme.txt",
    "config/includes.chroot/usr/share/nebulaos/logo.txt",
    "config/includes.chroot/etc/xdg/fastfetch/config.jsonc",
    "config/includes.chroot/etc/nebulaos/labwc/rc.xml",
    "config/includes.chroot/etc/nebulaos/labwc/themerc-override",
    "config/includes.chroot/etc/nebulaos/labwc/autostart",
    "config/includes.chroot/usr/local/bin/nebulaos-gpu",
    "config/includes.chroot/usr/local/lib/nebulaos/nebula_common.py",
    "config/includes.chroot/usr/local/bin/nebula-files",
    "config/includes.chroot/usr/local/bin/nebula-terminal",
    "config/includes.chroot/usr/local/bin/nebula-store",
    "config/includes.chroot/usr/local/bin/nebula-settings",
    "config/includes.chroot/usr/local/bin/nebula-shell",
               "config/includes.chroot/usr/local/lib/nebulaos/nebula_windows.py",
               "config/includes.chroot/usr/local/bin/nebulaos-autores",
    "config/includes.chroot/usr/local/bin/nebulaos-shell-loop",
    "config/includes.chroot/etc/nebulaos/wayfire.ini",
    "config/includes.chroot/etc/nebulaos/mako.conf",
    "config/includes.chroot/etc/live/config.conf.d/nebulaos.conf",
    "config/hooks/live/0500-nebulaos-no-debian.hook.chroot",
    "config/includes.chroot/usr/share/wayland-sessions/nebula.desktop",
    "config/includes.chroot/usr/local/bin/fastfetch",
    "config/includes.chroot/usr/local/bin/neofetch",
    "config/includes.chroot/usr/local/bin/nebulaos-startup",
    "config/includes.chroot/usr/local/lib/nebulaos/nebula_pages.py",
    "docs/index.html",
    "config/includes.chroot/usr/local/bin/nebula-notes",
    "config/includes.chroot/usr/local/bin/nebula-clock",
    "config/includes.chroot/usr/local/bin/nebula-paint",
    "config/includes.chroot/usr/share/icons/hicolor/scalable/apps/nebulaos.svg",
    "config/includes.chroot/usr/local/bin/nebulaos-session",
            "config/includes.chroot/usr/local/bin/nebulaos-gpu",
            "config/includes.chroot/etc/nebulaos/labwc/autostart",
    "config/includes.chroot/etc/systemd/system/nebulaos-live-autologin.service",
    "config/includes.chroot/etc/systemd/zram-generator.conf",
    "config/includes.chroot/usr/local/lib/nebulaos/live-autologin.sh",
    "config/includes.chroot/usr/local/lib/nebulaos/configure-calamares.py",
    "assets/wallpaper.svg",
    "assets/logo.svg",
    "assets/ring.svg",
    "assets/boot-bg.svg",
    "assets/grub-bg.svg",
]

errors = []


def check(ok, message):
    if not ok:
        errors.append(message)
        print("FAIL:", message)
    else:
        print("ok:  ", message)


for rel in REQUIRED:
    check((ROOT / rel).is_file(), "exists " + rel)

# YAML workflow parses
wf = ROOT / ".github/workflows/build-iso.yml"
if wf.is_file():
    try:
        data = yaml.safe_load(wf.read_text(encoding="utf-8"))
        check(isinstance(data, dict) and "jobs" in data, "workflow YAML is valid and has jobs")
    except yaml.YAMLError as err:
        check(False, "workflow YAML parses: " + str(err))

# Python compiles
for py_rel in ("config/includes.chroot/usr/local/lib/nebulaos/nebula_desk.py",
               "config/includes.chroot/usr/local/lib/nebulaos/calamares-job.py",
               "config/includes.chroot/usr/local/lib/nebulaos/install-extras.py",
               "config/includes.chroot/usr/local/bin/nebulaos-firstrun",
               "config/includes.chroot/usr/local/bin/nebula-stars",
               "config/includes.chroot/usr/local/bin/nebulaos-welcome",
               "config/includes.chroot/usr/local/lib/nebulaos/configure-calamares.py",
               "config/includes.chroot/usr/local/bin/nebula-shell",
               "config/includes.chroot/usr/local/lib/nebulaos/nebula_extras.py",
               "config/includes.chroot/usr/local/bin/nebulaos-wmconfig",
               "config/includes.chroot/usr/local/lib/nebulaos/nebula_windows.py",
               "config/includes.chroot/usr/local/bin/nebulaos-autores",
               "config/includes.chroot/usr/local/lib/nebulaos/nebula_common.py",
               "config/includes.chroot/usr/local/bin/nebula-files",
               "config/includes.chroot/usr/local/bin/nebula-terminal",
               "config/includes.chroot/usr/local/bin/nebula-store",
               "config/includes.chroot/usr/local/bin/nebula-settings"):
    py = ROOT / py_rel
    if py.is_file():
        try:
            compile(py.read_text(encoding="utf-8"), str(py), "exec")
            check(True, py.name + " compiles")
        except SyntaxError as err:
            check(False, py.name + " compiles: " + str(err))

# Shell scripts parse
for rel in ("build.sh", "config/hooks/live/0100-nebulaos-setup.hook.chroot",
            "config/hooks/live/0200-nebulaos-branding.hook.chroot",
            "config/hooks/live/0300-nebulaos-finish.hook.chroot",
            "config/hooks/live/0300-nebulaos-brand-binary.hook.binary",
            "config/hooks/live/0400-nebulaos-installer-pages.hook.chroot",
            "config/includes.chroot/usr/local/lib/nebulaos/live-autologin.sh",
            "config/includes.chroot/usr/local/bin/nebulaos-session",
            "config/includes.chroot/usr/local/bin/nebulaos-shell-loop",
            "config/hooks/live/0500-nebulaos-no-debian.hook.chroot"):
    p = ROOT / rel
    if p.is_file():
        shell = "bash" if rel.endswith(".sh") else "sh"
        res = subprocess.run([shell, "-n", str(p)], capture_output=True, text=True)
        check(res.returncode == 0, "shell syntax " + rel + " " + res.stderr.strip())

# Desktop files have the right header
for rel in REQUIRED:
    if rel.endswith(".desktop"):
        p = ROOT / rel
        if p.is_file():
            check(p.read_text(encoding="utf-8").startswith("[Desktop Entry]"), "desktop header " + rel)

# SVG artwork and XML files are well-formed
import xml.etree.ElementTree as ET
xml_files = sorted((ROOT / "assets").glob("*.svg")) + sorted(
    (ROOT / "config/includes.chroot/etc/calamares").rglob("*.svg")) + [ROOT / "config/includes.chroot/etc/nebulaos/labwc/rc.xml"]
for xp in xml_files:
    if xp.is_file():
        try:
            ET.parse(xp)
            check(True, "well-formed " + xp.name)
        except ET.ParseError as err:
            check(False, "well-formed " + xp.name + ": " + str(err))

# fastfetch config is valid JSON
import json
fcfg = ROOT / "config/includes.chroot/etc/xdg/fastfetch/config.jsonc"
if fcfg.is_file():
    try:
        json.loads(fcfg.read_text(encoding="utf-8"))
        check(True, "fastfetch config is valid JSON")
    except ValueError as err:
        check(False, "fastfetch config is valid JSON: " + str(err))

# Package list has real entries
pl = ROOT / "config/package-lists/nebulaos.list.chroot"
if pl.is_file():
    pkgs = [l.strip() for l in pl.read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.strip().startswith("#")]
    check(len(pkgs) > 20 and len(pkgs) == len(set(pkgs)), "package list has %d unique entries" % len(pkgs))

if errors:
    print("\n%d problem(s) found." % len(errors))
    sys.exit(1)
print("\nAll checks passed.")
