"""Fun things that are only in NebulaOS: skies, vibes, Nova and smart search."""

import ast
import math
import operator
import os
import random

import cairo

import nebula_common as nc

SKIES = os.path.join(os.path.expanduser("~"), "Pictures", "Skies")

# name: (sky colours, accent, terminal theme)
VIBES = {
    "Deep space": (((0.45, 0.22, 0.90), (0.10, 0.70, 0.90), (0.80, 0.20, 0.60)), "Violet", "Nebula"),
    "Aurora": (((0.05, 0.80, 0.55), (0.10, 0.45, 0.80), (0.55, 0.90, 0.30)), "Forest", "Matrix"),
    "Ember": (((0.90, 0.25, 0.15), (0.95, 0.60, 0.10), (0.60, 0.05, 0.30)), "Sunset", "Nebula"),
    "Cotton candy": (((0.95, 0.40, 0.70), (0.55, 0.60, 1.00), (0.70, 0.35, 0.90)), "Rose", "Midnight"),
    "Deep sea": (((0.05, 0.30, 0.75), (0.05, 0.75, 0.70), (0.20, 0.15, 0.55)), "Ocean", "Midnight"),
    "Golden hour": (((0.95, 0.70, 0.15), (0.85, 0.40, 0.10), (0.45, 0.20, 0.45)), "Gold", "Nebula"),
    "Synthwave": (((1.00, 0.10, 0.65), (0.05, 0.85, 0.95), (0.45, 0.05, 0.75)), "Neon", "Midnight"),
    "Mint": (((0.30, 0.90, 0.70), (0.10, 0.65, 0.65), (0.60, 0.95, 0.85)), "Mint", "Matrix"),
}


def make_sky(colours, seed=None, width=1920, height=1080, out=None):
    """Paint a one-of-a-kind space wallpaper and return where it was saved."""
    seed = random.randrange(1_000_000) if seed is None else seed
    rng = random.Random(seed)
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, width, height)
    cr = cairo.Context(surface)
    back = cairo.LinearGradient(0, 0, width, height)
    back.add_color_stop_rgb(0, 0.03, 0.02, 0.09)
    back.add_color_stop_rgb(1, 0.06, 0.04, 0.16)
    cr.set_source(back)
    cr.paint()

    def glow(x, y, radius, colour, strength):
        cloud = cairo.RadialGradient(x, y, 0, x, y, radius)
        cloud.add_color_stop_rgba(0, *colour, strength)
        cloud.add_color_stop_rgba(1, *colour, 0)
        cr.set_source(cloud)
        cr.arc(x, y, radius, 0, math.tau)
        cr.fill()

    # Clouds drift along a random curve so every sky has its own shape
    start, tilt, wave = rng.uniform(0.2, 0.8), rng.uniform(-0.5, 0.5), rng.uniform(0.05, 0.25)
    for _ in range(46):
        t = rng.random()
        x = width * t + rng.gauss(0, width * 0.06)
        y = height * (start + tilt * (t - 0.5) + wave * math.sin(t * 6)) + rng.gauss(0, height * 0.08)
        glow(x, y, rng.uniform(90, 380), rng.choice(colours), rng.uniform(0.05, 0.22))
    for _ in range(900):
        cr.set_source_rgba(1, 1, 1, rng.uniform(0.15, 0.9))
        cr.arc(rng.uniform(0, width), rng.uniform(0, height), rng.choice((0.6, 0.8, 1.0, 1.0, 1.6)), 0, math.tau)
        cr.fill()
    for _ in range(14):
        x, y, size = rng.uniform(0, width), rng.uniform(0, height), rng.uniform(6, 16)
        glow(x, y, size * 2.4, (1, 1, 1), 0.35)
        cr.set_source_rgba(1, 1, 1, 0.85)
        cr.move_to(x - size, y)
        for dx, dy in ((0, -size), (size, 0), (0, size), (-size, 0)):
            cr.curve_to(x, y, x, y, x + dx, y + dy)
        cr.fill()
    # A planet with a ring
    px, py, pr = rng.uniform(0.62, 0.9) * width, rng.uniform(0.12, 0.45) * height, rng.uniform(45, 110)
    body = cairo.RadialGradient(px - pr * 0.4, py - pr * 0.4, pr * 0.1, px, py, pr)
    colour = rng.choice(colours)
    body.add_color_stop_rgb(0, *(min(1, v + 0.35) for v in colour))
    body.add_color_stop_rgb(1, *(v * 0.25 for v in colour))
    cr.set_source(body)
    cr.arc(px, py, pr, 0, math.tau)
    cr.fill()
    cr.save()
    cr.translate(px, py)
    cr.rotate(rng.uniform(-0.5, 0.5))
    cr.scale(1, 0.28)
    cr.set_source_rgba(1, 1, 1, 0.35)
    cr.set_line_width(7)
    cr.arc(0, 0, pr * 1.7, -0.35, math.pi + 0.35)
    cr.restore()
    cr.stroke()

    path = out or os.path.join(SKIES, "sky-%06d.png" % seed)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    surface.write_to_png(path)
    return path


def use_vibe(name):
    """One click: new sky, matching accent colour and terminal colours."""
    colours, accent, terminal = VIBES[name]
    path = make_sky(colours)
    data = nc.load_settings()
    data.update(wallpaper=path, accent=accent, term_theme=terminal)
    nc.save_settings(data)


# ---- smart search: sums and shortcuts typed into the start menu ----
OPERATORS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
             ast.Mod: operator.mod, ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos,
             ast.FloorDiv: operator.floordiv}


def calculate(text):
    """The answer to a sum such as 12*(3+4), or None. Never runs code."""
    text = text.strip().replace("x", "*").replace("^", "**")
    if not text or len(text) > 60 or not any(ch in "+-*/%" for ch in text):
        return None

    def value(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            left, right = value(node.left), value(node.right)
            if isinstance(node.op, ast.Pow) and (abs(right) > 100 or abs(left) > 1e6):
                raise ValueError("too big")
            return OPERATORS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](value(node.operand))
        raise ValueError("not a sum")

    try:
        result = value(ast.parse(text, mode="eval").body)
        if abs(result) > 1e15:
            return None
        return "%g" % result if isinstance(result, float) else str(result)
    except (SyntaxError, ValueError, TypeError, ZeroDivisionError, OverflowError, RecursionError, MemoryError):
        return None


SHORTCUTS = (("wifi network internet", "Wi-Fi settings", "network"), ("bluetooth", "Bluetooth settings", "bluetooth"),
             ("sound volume audio", "Sound settings", "sound"), ("wallpaper theme colour color vibe sky", "Change the look", "look"),
             ("resolution screen display", "Display settings", "display"), ("taskbar dock pet widget", "Taskbar settings", "taskbar"),
             ("password keyboard time zone", "Keyboard, time and users", "personal"), ("sleep lock power battery", "Power settings", "power"))


def shortcut(text):
    words = text.lower().split()
    if not words or len(words[0]) < 3:
        return None
    for keys, title, page in SHORTCUTS:
        if any(key.startswith(words[0]) for key in keys.split()):
            return title, page
    return None


# ---- Nova, the taskbar companion ----
# pet name: (busy, music, asleep, working, happy, wink)
PETS = {
    "Nova": ("(>_<)", "(^o^)", "(-.-)zZ", "(o_o)", "(^-^)", "(^.~)"),
    "Cat": ("(=>.<=)", "(=^o^=)", "(=-.-=)zZ", "(=o.o=)", "(=^.^=)", "(=^.~=)"),
    "Robot": ("[x_x]", "[^o^]", "[-_-]zZ", "[o_o]", "[^_^]", "[^_~]"),
    "Ghost": ("~(>o<)~", "~(^o^)~", "~(-.-)~zZ", "~(o.o)~", "~(^.^)~", "~(^.~)~"),
}


def nova_face(cpu, music, quiet_ticks, tick, kind="Nova"):
    busy, song, asleep, working, happy, wink = PETS.get(kind, PETS["Nova"])
    if cpu > 0.85:
        return busy, "Phew, your computer is working really hard!"
    if music:
        return ("\u266a" + song if tick % 2 else song + "\u266a"), "I love this song!"
    if quiet_ticks > 30:
        return asleep, kind + " is napping. All is quiet."
    if cpu > 0.45:
        return working, "Something is busy..."
    return (happy if tick % 11 else wink), "Hi! I'm " + kind + ". Click me for a tip."


TIPS = ("Type a sum like 12*7 in the start menu.", "Right-click an app to put it in a folder.",
        "Settings > Appearance can paint you a brand new sky.", "Windows key + left or right snaps a window.",
        "Focus mode in quick settings hushes notifications.", "Right-click the desktop for a new folder.",
        "You can move the taskbar to the top in Settings.", "Middle-click an app on the taskbar to close it.")
