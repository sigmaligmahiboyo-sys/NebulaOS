#!/usr/bin/env python3
"""Sanity-check the NebulaOS project before spending 40 minutes on a build."""
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent

REQUIRED = [
    "build.sh",
    ".github/workflows/build-iso.yml",
    "config/package-lists/nebulaos.list.chroot",
    "config/hooks/live/0100-nebulaos-setup.hook.chroot",
    "config/includes.chroot/etc/dconf/profile/user",
    "config/includes.chroot/etc/dconf/db/local.d/00-nebulaos",
    "config/includes.chroot/etc/xdg/autostart/nebulaos-welcome.desktop",
    "config/includes.chroot/usr/share/applications/nebulaos-welcome.desktop",
    "config/includes.chroot/usr/local/bin/nebulaos-welcome",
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
py = ROOT / "config/includes.chroot/usr/local/bin/nebulaos-welcome"
if py.is_file():
    try:
        compile(py.read_text(encoding="utf-8"), str(py), "exec")
        check(True, "nebulaos-welcome compiles")
    except SyntaxError as err:
        check(False, "nebulaos-welcome compiles: " + str(err))

# Shell scripts parse
for rel in ("build.sh", "config/hooks/live/0100-nebulaos-setup.hook.chroot"):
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
