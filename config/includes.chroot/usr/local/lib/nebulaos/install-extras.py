#!/usr/bin/env python3
"""Runs inside the new system at the end of installing.

Saves the chosen look and layout, then installs the chosen desktops and apps one
at a time, so one failed download never spoils the others or the installation.
"""
import argparse
import json
import os
import subprocess
import sys

DATA = os.environ.get("NEBULA_DATA_DIR", "/etc/nebulaos")
STATE = os.environ.get("NEBULA_STATE_DIR", "/var/lib/nebulaos")
BACKPORTS_FILE = "/etc/apt/sources.list.d/nebulaos-backports.sources"


def apt(*args):
    env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")
    command = ["apt-get", "-y", "-o", "Acquire::Retries=3", "-o", "Dpkg::Options::=--force-confold"]
    return subprocess.run(command + list(args), env=env).returncode == 0


def add_backports():
    keys = [k for k in ("/usr/share/keyrings/debian-archive-keyring.gpg",
                        "/usr/share/keyrings/debian-archive-keyring.pgp") if os.path.exists(k)]
    with open(BACKPORTS_FILE, "w", encoding="utf-8") as fh:
        fh.write("Types: deb\nURIs: http://deb.debian.org/debian\nSuites: trixie-backports\nComponents: main\n")
        if keys:
            fh.write("Signed-By: " + keys[0] + "\n")


def split(values, known):
    return [v for v in ",".join(values).split(",") if v in known]


def main():
    parser = argparse.ArgumentParser()
    for name in ("look", "layout", "desktops", "apps", "gaming", "features"):
        parser.add_argument("--" + name, nargs="*", default=[])
    args = parser.parse_args()
    with open(os.path.join(DATA, "extras.json"), encoding="utf-8") as fh:
        catalog = json.load(fh)

    chosen = {}
    look = split(args.look, catalog["looks"])
    layout = split(args.layout, catalog["layouts"])
    if look:
        chosen["vibe"] = catalog["looks"][look[0]]
    if layout:
        chosen["settings"] = catalog["layouts"][layout[0]]
    with open(os.path.join(DATA, "chosen.json"), "w", encoding="utf-8") as fh:
        json.dump(chosen, fh, indent=2)

    wanted = [("desktops", i) for i in split(args.desktops, catalog["desktops"])]
    wanted += [("apps", i) for i in split(args.apps, catalog["apps"])]
    for group in ("gaming", "features"):
        wanted += [(group, i) for i in split(getattr(args, group), catalog.get(group, {}))]
    if not wanted:
        return 0
    if any(ident in catalog.get("i386", []) for _group, ident in wanted):
        # Steam is partly a 32-bit program
        subprocess.run(["dpkg", "--add-architecture", "i386"])
    if any(ident in catalog["backports"] for _group, ident in wanted):
        add_backports()
    failed = []
    if not apt("update"):
        print("apt-get update had problems, trying anyway")
    for count, (group, ident) in enumerate(wanted, 1):
        print("Installing %s (%d of %d)" % (ident, count, len(wanted)), flush=True)
        extra = ["-t", "trixie-backports"] if ident in catalog["backports"] else []
        if not apt("install", *extra, *catalog[group][ident]):
            failed.append(ident)
            apt("-f", "install")
            continue
        for command in catalog.get("post", {}).get(ident, []):
            if subprocess.run(command).returncode != 0:
                print("Could not switch on " + ident)

    # Keep the NebulaOS login screen, whatever the new desktops brought along
    if any(group == "desktops" for group, _ident in wanted) and os.path.exists("/usr/sbin/lightdm"):
        with open("/etc/X11/default-display-manager", "w", encoding="utf-8") as fh:
            fh.write("/usr/sbin/lightdm\n")
        for other in ("gdm3", "sddm"):
            subprocess.run(["systemctl", "disable", other], stderr=subprocess.DEVNULL)
        subprocess.run(["systemctl", "enable", "--force", "lightdm"])

    if failed:
        os.makedirs(STATE, exist_ok=True)
        with open(os.path.join(STATE, "extras-failed"), "w", encoding="utf-8") as fh:
            fh.write(", ".join(failed) + "\n")
        print("Could not install: " + ", ".join(failed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
