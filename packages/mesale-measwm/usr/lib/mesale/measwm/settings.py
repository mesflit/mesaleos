"""Mesale's measwm session: turns Mesale Center's choices into measwm settings.

usage: settings.py write | daemon

Mesale Center stores its choices in ~/.config/mesale/measwm.json. This writes them, with the
accent and pointer chosen on the Look page, to ~/.config/mesale/measwm.kdl, which
/etc/measwm/config.kdl includes; measwm reloads it as soon as it changes. The daemon (started
by measwm) rewrites the file when the Look page changes, and keeps swayidle locking the screen
after the chosen time. The user's own ~/.config/measwm/config.kdl, when there is one, is never
touched: it replaces /etc/measwm/config.kdl, include and all.
"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys

sys.path.insert(0, "/usr/lib/mesale/center")
from accents import ACCENTS  # noqa: E402

CONFIG = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
SETTINGS = os.path.join(CONFIG, "mesale", "measwm.json")
OUTPUT = os.path.join(CONFIG, "mesale", "measwm.kdl")
COBALT = "#3b2cff"   # Mesale's own blue, measwm's default accent

DEFAULTS = {
    "theme": "horizon", "gaps": 12, "border": 2, "column_width": 0.5, "center": "never",
    "animations": True, "animation_ms": 180, "blur": True,
    "bar": True, "clock": "%H:%M", "date": "%a %d %b",
    "focus_follows_mouse": False,
    "kb_layout": "", "kb_variant": "", "kb_options": "", "repeat_delay": 300, "repeat_rate": 30,
    "tap_to_click": True, "natural_scroll": True, "disable_while_typing": True,
    "pointer_flat": True, "pointer_speed": 0,
    "xwayland": True, "lock_minutes": 10,
    # Display name -> {"scale": 1.5 or 0 for automatic, "mode": "1920x1080@60.000Hz" or "", "off": bool}
    "outputs": {},
}
CHOICES = {
    "theme": ("horizon", "tiles"),
    "center": ("never", "on-overflow", "always"),
    "column_width": (0.333, 0.5, 0.667, 1.0),
}


def outputs_now():
    """The displays measwm drives now, as it lists them."""
    path = os.path.join(os.environ.get("XDG_RUNTIME_DIR", ""), "measwm", "outputs.json")
    try:
        with open(path) as file:
            found = json.load(file)
        return [o for o in found if isinstance(o, dict) and isinstance(o.get("name"), str)]
    except (OSError, ValueError):
        return []


def mode_text(mode):
    """[w, h, refresh in mHz] as measwm's mode setting."""
    w, h, refresh = mode
    return f"{w}x{h}@{refresh / 1000:.3f}Hz"


def output_lines(outputs):
    lines = []
    for name, o in sorted(outputs.items()):
        if not isinstance(o, dict):
            continue
        if o.get("off"):
            lines.append(f"output {q(name)} {{ off; }}")
            continue
        body = []
        scale = o.get("scale") or 0
        if isinstance(scale, (int, float)) and 0.5 <= scale <= 4:
            body.append(f"scale {float(scale)}")
        mode = o.get("mode") or ""
        if isinstance(mode, str) and re.fullmatch(r"\d+x\d+(@[\d.]+Hz)?", mode):
            body.append(f"mode {q(mode)}")
        if body:
            lines.append(f"output {q(name)} {{ " + "; ".join(body) + "; }")
    return lines


def keyboard():
    """The layout chosen in the installer, from /etc/default/keyboard."""
    found = {}
    try:
        with open("/etc/default/keyboard") as file:
            for line in file:
                key, _, value = line.strip().partition("=")
                found[key] = value.strip('"')
    except OSError:
        pass
    return found.get("XKBLAYOUT") or "us", found.get("XKBVARIANT", ""), found.get("XKBOPTIONS", "")


def load():
    settings = dict(DEFAULTS)
    try:
        with open(SETTINGS) as file:
            saved = json.load(file)
        for key, value in saved.items():
            if key not in DEFAULTS:
                continue
            if isinstance(DEFAULTS[key], float) and isinstance(value, int) and not isinstance(value, bool):
                value = float(value)
            if type(value) is type(DEFAULTS[key]) and (key not in CHOICES or value in CHOICES[key]):
                settings[key] = value
    except (OSError, ValueError, AttributeError):
        pass
    if not settings["kb_layout"]:
        settings["kb_layout"], settings["kb_variant"], options = keyboard()
        settings["kb_options"] = settings["kb_options"] or options
    return settings


def save(key, value):
    """Store one choice and write measwm's file at once."""
    try:
        with open(SETTINGS) as file:
            saved = json.load(file)
    except (OSError, ValueError):
        saved = {}
    saved[key] = value
    atomic_write(SETTINGS, json.dumps(saved, indent=1))
    write()


def atomic_write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".new", "w") as file:
        file.write(text)
    os.replace(path + ".new", path)


def look():
    """Accent, pointer and icons from the Look page (GNOME's interface settings)."""
    result = {"accent": "blue", "cursor": "", "cursor_size": 24, "icons": ""}
    try:
        from gi.repository import Gio
    except ImportError:
        return result
    source = Gio.SettingsSchemaSource.get_default()
    schema = source.lookup("org.gnome.desktop.interface", True) if source else None
    if schema is None:
        return result
    store = Gio.Settings.new("org.gnome.desktop.interface")
    for key, name in (("accent", "accent-color"), ("cursor", "cursor-theme"), ("cursor_size", "cursor-size"),
                      ("icons", "icon-theme")):
        if schema.has_key(name):
            result[key] = store.get_value(name).unpack()
    return result


def accent_hex(name):
    """Blue, the default, is Mesale's cobalt rather than GNOME's blue."""
    return COBALT if name == "blue" else ACCENTS.get(name, COBALT)


def q(text):
    """A KDL string."""
    return json.dumps(str(text), ensure_ascii=False)


def b(value):
    return "#true" if value else "#false"


def kdl(s, lk):
    lines = [
        "// Written by Mesale Center; changes here are replaced. Your own settings go in",
        "// ~/.config/measwm/config.kdl (start from `measwm --default-config`).",
        f"theme {q(s['theme'])}",
        f"accent {q(accent_hex(lk['accent']))}",
        f"blur {b(s['blur'])}",
        f"icon-theme {q(lk['icons'])}",
        f"xwayland {b(s['xwayland'])}",
        "layout {",
        f"    gaps {int(s['gaps'])}",
        f"    default-column-width {s['column_width']}",
        f"    center-focused-column {q(s['center'])}",
        f"    border width={int(s['border'])}",
        "}",
        "animations {",
        f"    enabled {b(s['animations'])}",
        f"    duration-ms {int(s['animation_ms'])}",
        "}",
        "bar {",
        f"    enabled {b(s['bar'])}",
        f"    clock {q(s['clock'])}",
        f"    date {q(s['date'])}",
        "}",
        "input {",
        "    keyboard {",
        f"        layout {q(s['kb_layout'])}",
        f"        variant {q(s['kb_variant'])}",
        f"        options {q(s['kb_options'])}",
        f"        repeat-delay {int(s['repeat_delay'])}",
        f"        repeat-rate {int(s['repeat_rate'])}",
        "    }",
        "    touchpad {",
        f"        tap {b(s['tap_to_click'])}",
        f"        natural-scroll {b(s['natural_scroll'])}",
        f"        disable-while-typing {b(s['disable_while_typing'])}",
        "    }",
        "    mouse {",
        f"        accel-profile {q('flat' if s['pointer_flat'] else 'adaptive')}",
        f"        accel-speed {max(-100, min(100, int(s['pointer_speed']))) / 100}",
        "    }",
        f"    focus-follows-mouse {b(s['focus_follows_mouse'])}",
        "}",
    ]
    lines += output_lines(s["outputs"])
    if lk["cursor"]:
        lines += ["environment {",
                  f"    XCURSOR_THEME {q(lk['cursor'])}",
                  f"    XCURSOR_SIZE {q(int(lk['cursor_size']))}",
                  "}"]
    return "\n".join(lines) + "\n"


def write():
    text = kdl(load(), look())
    try:
        with open(OUTPUT) as file:
            if file.read() == text:
                return
    except OSError:
        pass
    atomic_write(OUTPUT, text)


# The session's helper ---------------------------------------------------------------------

def locker():
    for argv in (["swaylock", "-f", "-c", "0b1026"], ["hyprlock"], ["gtklock", "-d"]):
        if shutil.which(argv[0]):
            return argv
    return None


class Idle:
    """swayidle, locking after the chosen minutes and before sleep."""

    def __init__(self):
        self.process = None
        self.minutes = None

    def update(self, minutes):
        if minutes == self.minutes and self.process and self.process.poll() is None:
            return
        self.stop()
        self.minutes = minutes
        lock = locker()
        if not lock or not shutil.which("swayidle"):
            return
        command = " ".join(lock)
        argv = ["swayidle", "-w"]
        if minutes > 0:
            argv += ["timeout", str(minutes * 60), command]
        argv += ["before-sleep", command]
        self.process = subprocess.Popen(argv)

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
        self.process = None


def daemon():
    from gi.repository import Gio, GLib

    idle = Idle()

    def refresh(*_args):
        try:
            write()
        except OSError as error:
            print(f"measwm settings: {error}", file=sys.stderr)
        idle.update(load()["lock_minutes"])

    refresh()
    watches = []
    source = Gio.SettingsSchemaSource.get_default()
    if source and source.lookup("org.gnome.desktop.interface", True):
        interface = Gio.Settings.new("org.gnome.desktop.interface")
        interface.connect("changed", refresh)
        watches.append(interface)
    os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
    monitor = Gio.File.new_for_path(SETTINGS).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)
    monitor.connect("changed", lambda *_a: refresh())
    watches.append(monitor)

    loop = GLib.MainLoop()
    # measwm starts this; when its socket goes, so does the session.
    socket = os.path.join(os.environ.get("XDG_RUNTIME_DIR", ""), os.environ.get("WAYLAND_DISPLAY", ""))

    def session_alive():
        if not os.path.exists(socket):
            loop.quit()
            return False
        return True

    if os.environ.get("WAYLAND_DISPLAY"):
        GLib.timeout_add_seconds(10, session_alive)
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sig, loop.quit)
    try:
        loop.run()
    finally:
        idle.stop()


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "write"
    if command == "daemon":
        daemon()
    elif command == "write":
        write()
    else:
        sys.exit(__doc__)
