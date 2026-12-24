#!/usr/bin/env python3
"""Installer job: passes your choices to install-extras.py inside the new system.

It never fails the installation: anything missed can be added later.
"""
import os
import re
import subprocess

import libcalamares

SCRIPT = "/usr/local/lib/nebulaos/install-extras.py"
status = "Adding your look and extras"


def pretty_name():
    return "Adding your look and extras"


def pretty_status_message():
    return status


def progress(line):
    global status
    libcalamares.utils.debug(line.rstrip())
    found = re.match(r"Installing (\S+) \((\d+) of (\d+)\)", line)
    if found:
        status = "Installing %s (%s of %s). This can take a while." % found.groups()
        libcalamares.job.setprogress((int(found.group(2)) - 1) / int(found.group(3)))


def run():
    arguments = []
    for name in ("look", "layout", "desktops", "apps", "gaming", "features"):
        value = libcalamares.globalstorage.value("packagechooser_" + name)
        arguments += ["--" + name, str(value or "")]
    try:
        test = os.environ.get("NEBULA_EXTRAS_TEST")
        if test:
            subprocess.run([test] + arguments, check=True)
        else:
            libcalamares.utils.target_env_process_output(["/usr/bin/python3", "-u", SCRIPT] + arguments, progress)
    except Exception as err:
        libcalamares.utils.warning("NebulaOS extras were not added: " + str(err))
    return None
