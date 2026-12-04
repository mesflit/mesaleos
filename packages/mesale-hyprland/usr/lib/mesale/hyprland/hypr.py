"""Mesale's Hyprland session. Writes the configuration of Hyprland and of the apps around it
from Mesale's settings, and keeps them in step with Mesale Center.

usage: hyprland-tool config | daemon | power | screenshot [area] | clipboard

Hyprland changed its configuration language twice, so the configuration is generated for the
installed version: hyprlang before 0.53, hyprlang with rule blocks in 0.53 and 0.54, Lua from 0.55.
Everything is written to the runtime directory; the user's own files are only read:
~/.config/mesale/hyprland.json (Mesale Center), ~/.config/hypr/monitors.conf (nwg-displays),
and ~/.config/hypr/user.conf or user.lua for anything else.
"""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, "/usr/lib/mesale/center")
from accents import ACCENTS  # noqa: E402

TOOL = "/usr/lib/mesale/hyprland-tool"
TEMPLATES = "/usr/share/mesale/hyprland"
CONFIG = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
SETTINGS = os.path.join(CONFIG, "mesale", "hyprland.json")
HYPR = os.path.join(CONFIG, "hypr")
RUN = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or f"/tmp/mesale-{os.getuid()}", "mesale")
POLKIT_AGENTS = ["/usr/libexec/hyprpolkitagent", "/usr/lib/hyprpolkitagent/hyprpolkitagent",
                 "/usr/libexec/polkit-mate-authentication-agent-1",
                 "/usr/lib/mate-polkit/polkit-mate-authentication-agent-1"]

DEFAULTS = {
    "gaps": 10, "rounding": 18, "border": 2, "blur": True, "blur_size": 8, "opacity": 100,
    "animations": True, "follow_mouse": True, "layout": "dwindle",
    "kb_layout": "", "kb_variant": "", "natural_scroll": True, "tap_to_click": True, "pointer_speed": 0,
    "lock_minutes": 10, "screen_off_minutes": 15,
}

# Mesale's terminal palette (the same as Ptyxis'): foreground, background, then colours 0 to 15
PALETTE = {
    False: ("1c2b40", "f4f8fe", "1c2b40 c8432a 2f8f4e b26b12 2f6fc4 8a4fc0 1f8aa0 c9d4e3 "
                                "56677f e2502a 3aa35d c98318 3f83d8 9d62d4 2a9db4 eef3fa"),
    True: ("e4ecf8", "0e1726", "1b2638 ef6a4c 6cc78a ffc27a 5b9ae6 c792ea 5cc6d9 cfd9e8 "
                               "5a6b85 ff8a6e 8fdca6 ffd7a3 8cbcf5 dcb2f5 8fdbe8 f2f7ff"),
}
FLOATING = r"^(pavucontrol|org\.pulseaudio\.pavucontrol|blueman-manager|nm-connection-editor|org\.mesale\.Center" \
           r"|nwg-displays|xdg-desktop-portal-gtk|org\.gnome\.Calculator)$"
BLURRED = ["waybar", "swaync-control-center", "swaync-notification-window", "launcher"]


# Settings ------------------------------------------------------------------------------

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
    return found.get("XKBLAYOUT") or "us", found.get("XKBVARIANT", "")


def load():
    settings = dict(DEFAULTS)
    try:
        with open(SETTINGS) as file:
            saved = json.load(file)
        settings.update({k: v for k, v in saved.items() if k in DEFAULTS and type(v) is type(DEFAULTS[k])})
    except (OSError, ValueError, AttributeError):
        pass
    if not settings["kb_layout"]:
        settings["kb_layout"], settings["kb_variant"] = keyboard()
    return settings


def save(key, value):
    """Store one setting; the session's daemon sees the file change and applies it."""
    try:
        with open(SETTINGS) as file:
            saved = json.load(file)
    except (OSError, ValueError):
        saved = {}
    saved[key] = value
    os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
    with open(SETTINGS + ".new", "w") as file:
        json.dump(saved, file, indent=1)
    os.replace(SETTINGS + ".new", SETTINGS)


def version():
    """Hyprland's version as a tuple; the newest is assumed when it cannot be read."""
    try:
        out = subprocess.run(["Hyprland", "--version"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired):
        out = ""
    for pattern in (r"[Tt]ag:? v?(\d+)\.(\d+)\.(\d+)", r"Hyprland v?(\d+)\.(\d+)\.(\d+)", r"(\d+)\.(\d+)\.(\d+)"):
        match = re.search(pattern, out)
        if match:
            return tuple(int(n) for n in match.groups())
    return (99, 0, 0)


def foot_colors():
    """foot 1.24 renamed [colors] to [colors-dark] and 1.28 dropped the old name."""
    try:
        out = subprocess.run(["foot", "--version"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired):
        out = ""
    match = re.search(r"(\d+)\.(\d+)\.(\d+)", out)
    return "colors" if match and tuple(int(n) for n in match.groups()) < (1, 24, 0) else "colors-dark"


def dialect(ver):
    return "lua" if ver >= (0, 55, 0) else "blocks" if ver >= (0, 53, 0) else "legacy"


# Theme ---------------------------------------------------------------------------------

def gsettings():
    """Look settings shared with GNOME: accent, light or dark, wallpaper, pointer."""
    from gi.repository import Gio
    source = Gio.SettingsSchemaSource.get_default()

    def get(schema, key, default):
        found = source.lookup(schema, True) if source else None
        if found is None or not found.has_key(key):
            return default
        value = Gio.Settings.new(schema).get_value(key)
        return value.unpack()

    dark = get("org.gnome.desktop.interface", "color-scheme", "default") == "prefer-dark"
    uri = get("org.gnome.desktop.background", "picture-uri-dark" if dark else "picture-uri", "")
    return {
        "dark": dark,
        "accent": get("org.gnome.desktop.interface", "accent-color", "blue"),
        "wallpaper": Gio.File.new_for_uri(uri).get_path() if uri else "",
        "cursor": get("org.gnome.desktop.interface", "cursor-theme", "Adwaita"),
        "cursor_size": get("org.gnome.desktop.interface", "cursor-size", 24),
    }


COBALT = "3b2cff"   # Mesale's own blue: borders, the star, the lock screen


def accent_hex(look):
    """The accent picked in Look. Blue, the default, is Mesale's cobalt rather than GNOME's blue."""
    if look["accent"] == "blue":
        return COBALT
    return ACCENTS.get(look["accent"], ACCENTS["blue"]).lstrip("#")


def tokens(look):
    """Colours for the templates: glass like the GNOME session, accent from Look."""
    dark, accent = look["dark"], accent_hex(look)
    fg, bg, colors = PALETTE[dark]
    glass = "6,5,30,0.7" if dark else "255,255,255,0.42"
    popup = "8,6,36,0.88" if dark else "246,249,255,0.86"
    edge = "185,189,240,0.18" if dark else "255,255,255,0.55"
    values = {
        "ACCENT": "#" + accent, "ACCENT_HEX": accent, "COBALT": "#" + COBALT, "COBALT_HEX": COBALT, "FG": "#" + fg, "FG_HEX": fg,
        "MUTED": "#9da2d6" if dark else "#56677f",
        "BAR_BG": f"rgba({glass})", "POPUP_BG": f"rgba({popup})", "EDGE": f"rgba({edge})",
        "POPUP_HEX": ("080624" if dark else "f6f9ff") + "e0", "EDGE_HEX": ("b9bdf02e" if dark else "ffffff8c"),
        "TERM_FG": fg, "TERM_BG": bg, "SELECTION_HEX": accent + "55",
        "WALLPAPER": look["wallpaper"], "RUN": RUN, "FOOT_COLORS": foot_colors(),
    }
    values.update({f"C{i}": c for i, c in enumerate(colors.split())})
    return values


def render(name, values):
    with open(os.path.join(TEMPLATES, name)) as file:
        text = file.read()
    return re.sub(r"@([A-Z0-9_]+)@", lambda m: str(values.get(m[1], m[0])), text)


# Hyprland ------------------------------------------------------------------------------

class Color(str):
    """rrggbbaa"""


class Gradient(tuple):
    """Colours (rrggbbaa) and, last, an angle in degrees: for borders"""


def options(s, look, ver):
    accent = accent_hex(look)
    gaps = max(0, int(s["gaps"]))
    result = {
        "general": {
            "gaps_in": gaps // 2, "gaps_out": gaps, "border_size": int(s["border"]),
            "col.active_border": Gradient((accent + "ee", "ffffffcc", 45)),
            "col.inactive_border": Color("b9bdf029" if look["dark"] else "ffffff80"),
            "layout": s["layout"] if s["layout"] in ("dwindle", "master") else "dwindle",
            "resize_on_border": True,
        },
        "decoration": {
            "rounding": int(s["rounding"]), "active_opacity": 1.0,
            "inactive_opacity": round(min(max(s["opacity"], 50), 100) / 100, 2),
            "shadow": {"enabled": True, "range": 18, "render_power": 3, "color": Color("0a102044")},
            "blur": {"enabled": bool(s["blur"]), "size": int(s["blur_size"]), "passes": 3, "vibrancy": 0.17},
        },
        "animations": {"enabled": bool(s["animations"])},
        "input": {
            "kb_layout": s["kb_layout"], "kb_variant": s["kb_variant"],
            "kb_options": "grp:alt_shift_toggle" if "," in s["kb_layout"] else "",
            "follow_mouse": 1 if s["follow_mouse"] else 2,
            "sensitivity": round(max(-100, min(100, s["pointer_speed"])) / 100, 2),
            "touchpad": {"natural_scroll": bool(s["natural_scroll"]), "tap-to-click": bool(s["tap_to_click"])},
        },
        "dwindle": {"preserve_split": True},
        "misc": {"disable_hyprland_logo": True, "disable_splash_rendering": True, "force_default_wallpaper": 0,
                 "background_color": Color("0e1726ff" if look["dark"] else "dce6fbff")},
    }
    if ver < (0, 51, 0):
        result["gestures"] = {"workspace_swipe": True}
    return result


# Animations: a soft ease, windows pop in a little
CURVES = {"sky": (0.22, 1, 0.36, 1), "quick": (0.15, 0, 0.1, 1)}
ANIMATIONS = [("windows", 5, "sky", "popin 88%"), ("windowsOut", 3, "quick", "popin 88%"), ("fade", 4, "quick", ""),
              ("border", 6, "sky", ""), ("layers", 4, "sky", "fade"), ("workspaces", 5, "sky", "slide")]


def bindings():
    """(keys, action, argument, flags). Keys: modifiers then the key, separated by spaces."""
    b = []

    def bind(keys, action, argument=None, **flags):
        b.append((keys.split(), action, argument, flags))

    bind("SUPER Return", "exec", "foot")
    bind("SUPER space", "exec", "fuzzel")
    bind("SUPER E", "exec", "nautilus --new-window")
    bind("SUPER I", "exec", "mesale-center")
    bind("SUPER Q", "close")
    bind("SUPER F", "fullscreen")
    bind("SUPER T", "float")
    bind("SUPER V", "exec", f"{TOOL} clipboard")
    bind("SUPER L", "exec", "loginctl lock-session")
    bind("SUPER N", "exec", "swaync-client -t -sw")
    bind("SUPER Escape", "exec", f"{TOOL} power")
    bind("Print", "exec", f"{TOOL} screenshot area")
    bind("SHIFT Print", "exec", f"{TOOL} screenshot")
    bind("ALT Tab", "cycle")
    for direction in ("left", "right", "up", "down"):
        bind(f"SUPER {direction}", "focus", direction)
        bind(f"SUPER SHIFT {direction}", "move", direction)
    for n in range(1, 10):
        bind(f"SUPER {n}", "workspace", n)
        bind(f"SUPER SHIFT {n}", "to_workspace", n)
    bind("SUPER mouse:272", "drag", mouse=True)
    bind("SUPER mouse:273", "resize", mouse=True)
    for key, command in (("XF86AudioRaiseVolume", "wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+"),
                         ("XF86AudioLowerVolume", "wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"),
                         ("XF86MonBrightnessUp", "brightnessctl -n2 set 5%+"),
                         ("XF86MonBrightnessDown", "brightnessctl -n2 set 5%-")):
        bind(key, "exec", command, locked=True, repeating=True)
    for key, command in (("XF86AudioMute", "wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"),
                         ("XF86AudioMicMute", "wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle"),
                         ("XF86AudioPlay", "playerctl play-pause"), ("XF86AudioPause", "playerctl play-pause"),
                         ("XF86AudioNext", "playerctl next"), ("XF86AudioPrev", "playerctl previous")):
        bind(key, "exec", command, locked=True)
    bind("XF86Launch3", "exec", "mesale-center --nitro")   # the NitroSense key
    return b


def autostart():
    commands = [
        "dbus-update-activation-environment --systemd WAYLAND_DISPLAY XDG_CURRENT_DESKTOP XDG_CONFIG_DIRS "
        "HYPRLAND_INSTANCE_SIGNATURE",
        f"{TOOL} daemon",
        "wl-paste --watch cliphist store",
        "nm-applet --indicator",
        "blueman-applet",
    ]
    agent = next((path for path in POLKIT_AGENTS if os.access(path, os.X_OK)), None)
    if agent:
        commands.append(agent)
    return commands


def environment(look):
    return [("XCURSOR_THEME", look["cursor"]), ("XCURSOR_SIZE", str(look["cursor_size"])),
            ("QT_QPA_PLATFORM", "wayland;xcb"), ("ELECTRON_OZONE_PLATFORM_HINT", "auto")]


def monitors():
    """monitor= lines nwg-displays wrote, if any."""
    try:
        with open(os.path.join(HYPR, "monitors.conf")) as file:
            return [line.split("=", 1)[1].strip() for line in file
                    if re.match(r"\s*monitor\s*=", line)]
    except OSError:
        return []


# hyprlang ------------------------------------------------------------------------------

def conf_value(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, Color):
        return f"rgba({value})"
    if isinstance(value, Gradient):
        return " ".join(f"rgba({c})" for c in value[:-1]) + f" {value[-1]}deg"
    return str(value)


def conf_section(name, values, depth=0):
    pad = "    " * depth
    lines = [f"{pad}{name} {{"]
    for key, value in values.items():
        if isinstance(value, dict):
            lines += conf_section(key, value, depth + 1)
        else:
            lines.append(f"{pad}    {key} = {conf_value(value)}")
    return lines + [f"{pad}}}"]


CONF_DISPATCH = {
    "exec": lambda a: f"exec, {a}", "close": lambda a: "killactive,", "fullscreen": lambda a: "fullscreen, 0",
    "float": lambda a: "togglefloating,", "focus": lambda a: f"movefocus, {a[0]}",
    "move": lambda a: f"movewindow, {a[0]}", "workspace": lambda a: f"workspace, {a}",
    "to_workspace": lambda a: f"movetoworkspace, {a}", "cycle": lambda a: "cyclenext,",
    "drag": lambda a: "movewindow", "resize": lambda a: "resizewindow",
}


def hyprlang(s, look, ver):
    lines = ["# Generated by Mesale OS for Hyprland %d.%d.%d. Mesale Center changes it;" % ver,
             "# put your own lines in ~/.config/hypr/user.conf", ""]
    # highrr: the panel's full refresh rate (a 165 Hz laptop otherwise gets 60 Hz)
    lines.append("monitor = , highrr, auto, auto")
    lines += [f"monitor = {m}" for m in monitors()]
    lines += [f"env = {k},{v}" for k, v in environment(look)]
    lines += [f"exec-once = {c}" for c in autostart()]
    lines.append("")
    for name, values in options(s, look, ver).items():
        if name == "animations":
            values = dict(values)
            lines.append("animations {")
            lines.append(f"    enabled = {conf_value(values['enabled'])}")
            lines += [f"    bezier = {n}, " + ", ".join(map(str, p)) for n, p in CURVES.items()]
            for leaf, speed, curve, style in ANIMATIONS:
                lines.append(f"    animation = {leaf}, 1, {speed}, {curve}" + (f", {style}" if style else ""))
            lines.append("}")
        else:
            lines += conf_section(name, values)
    if ver >= (0, 51, 0):
        lines.append("gesture = 3, horizontal, workspace")
    lines.append("")
    for keys, action, argument, flags in bindings():
        kind = "bind" + ("l" if flags.get("locked") else "") + ("e" if flags.get("repeating") else "") + \
            ("m" if flags.get("mouse") else "")
        lines.append(f"{kind} = {' '.join(keys[:-1])}, {keys[-1]}, {CONF_DISPATCH[action](argument)}")
    lines.append("")
    if ver >= (0, 53, 0):
        lines += ["windowrule {", "    name = mesale-floating", f"    match:class = {FLOATING}",
                  "    float = true", "}",
                  "layerrule {", "    name = mesale-glass", f"    match:namespace = ^({'|'.join(BLURRED)})$",
                  "    blur = true", "    ignore_alpha = 0.2", "}"]
    else:
        rule = "windowrule" if ver >= (0, 48, 0) else "windowrulev2"
        lines.append(f"{rule} = float, class:{FLOATING}")
        for name in BLURRED:
            lines += [f"layerrule = blur, {name}", f"layerrule = ignorealpha 0.2, {name}"]
    user = os.path.join(HYPR, "user.conf")
    if os.path.exists(user):
        lines += ["", f"source = {user}"]
    return "\n".join(lines) + "\n"


# Lua -----------------------------------------------------------------------------------

def lua_string(text):
    return json.dumps(text, ensure_ascii=False)


def lua_key(key):
    key = key.replace("-", "_")   # tap-to-click is tap_to_click in Lua
    return key if re.fullmatch(r"[A-Za-z_]\w*", key) else f"[{lua_string(key)}]"


def lua_value(value, key="", depth=1):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, Gradient):
        colours = ", ".join(lua_string(f"rgba({c})") for c in value[:-1])
        return f"{{ colors = {{ {colours} }}, angle = {value[-1]} }}"
    if isinstance(value, Color):
        # Borders take colour strings, other colours a 0xAARRGGBB number
        return lua_string(f"rgba({value})") if "border" in key else f"0x{value[6:]}{value[:6]}"
    if isinstance(value, str):
        return lua_string(value)
    if isinstance(value, dict):
        pad = "    " * depth
        items = [f"{pad}    {lua_key(k)} = {lua_value(v, k, depth + 1)}," for k, v in nest(value).items()]
        return "{\n" + "\n".join(items) + f"\n{pad}}}"
    return repr(value)


def nest(values):
    """col.active_border = x  ->  col = { active_border = x }"""
    out = {}
    for key, value in values.items():
        head, _, rest = key.partition(".")
        if rest:
            out.setdefault(head, {})[rest] = value
        else:
            out[key] = value
    return out


LUA_DISPATCH = {
    "exec": lambda a: f"hl.dsp.exec_cmd({lua_string(a)})", "close": lambda a: "hl.dsp.window.close()",
    "fullscreen": lambda a: "hl.dsp.window.fullscreen()",
    "float": lambda a: 'hl.dsp.window.float({ action = "toggle" })',
    "focus": lambda a: f'hl.dsp.focus({{ direction = "{a}" }})',
    "move": lambda a: f'hl.dsp.window.move({{ direction = "{a}" }})',
    "workspace": lambda a: f"hl.dsp.focus({{ workspace = {a} }})",
    "to_workspace": lambda a: f"hl.dsp.window.move({{ workspace = {a} }})",
    "cycle": lambda a: "hl.dsp.window.cycle_next()", "drag": lambda a: "hl.dsp.window.drag()",
    "resize": lambda a: "hl.dsp.window.resize()",
}


def lua_monitor(line):
    parts = [p.strip() for p in line.split(",")]
    if len(parts) >= 2 and parts[1] == "disable":
        return f"hl.monitor({{ output = {lua_string(parts[0])}, disabled = true }})"
    if len(parts) < 4:
        return None
    fields = [f"output = {lua_string(parts[0])}", f"mode = {lua_string(parts[1])}",
              f"position = {lua_string(parts[2])}", f"scale = {lua_string(parts[3])}"]
    if "transform" in parts[4:-1]:
        fields.append(f"transform = {int(parts[parts.index('transform') + 1])}")
    return "hl.monitor({ " + ", ".join(fields) + " })"


def lua(s, look, ver):
    lines = ["-- Generated by Mesale OS for Hyprland %d.%d.%d. Mesale Center changes it;" % ver,
             "-- put your own lines in ~/.config/hypr/user.lua", ""]
    lines.append('hl.monitor({ output = "", mode = "highrr", position = "auto", scale = "auto" })')
    lines += [m for m in map(lua_monitor, monitors()) if m]
    lines += [f"hl.env({lua_string(k)}, {lua_string(v)})" for k, v in environment(look)]
    lines.append('hl.on("hyprland.start", function()')
    lines += [f"    hl.exec_cmd({lua_string(c)})" for c in autostart()]
    lines += ["end)", ""]
    lines.append(f"hl.config({lua_value(options(s, look, ver), depth=0)})")
    for name, (x1, y1, x2, y2) in CURVES.items():
        lines.append(f'hl.curve("{name}", {{ type = "bezier", points = {{ {{{x1}, {y1}}}, {{{x2}, {y2}}} }} }})')
    for leaf, speed, curve, style in ANIMATIONS:
        extra = f", style = {lua_string(style)}" if style else ""
        lines.append(f'hl.animation({{ leaf = "{leaf}", enabled = true, speed = {speed}, bezier = "{curve}"{extra} }})')
    lines.append('hl.gesture({ fingers = 3, direction = "horizontal", action = "workspace" })')
    lines.append("")
    for keys, action, argument, flags in bindings():
        opts = [f"{k} = true" for k in ("locked", "repeating", "mouse") if flags.get(k)]
        extra = ", { " + ", ".join(opts) + " }" if opts else ""
        lines.append(f"hl.bind({lua_string(' + '.join(keys))}, {LUA_DISPATCH[action](argument)}{extra})")
    lines.append("")
    lines.append(f'hl.window_rule({{ name = "mesale-floating", match = {{ class = {lua_string(FLOATING)} }}, '
                 "float = true })")
    lines.append(f'hl.layer_rule({{ name = "mesale-glass", match = {{ namespace = '
                 f'{lua_string("^(" + "|".join(BLURRED) + ")$")} }}, blur = true, ignore_alpha = 0.2 }})')
    user = os.path.join(HYPR, "user.lua")
    if os.path.exists(user):
        lines += ["", f"require({lua_string(user)})"]
    return "\n".join(lines) + "\n"


# The other apps ----------------------------------------------------------------------

def hypridle(s, ver):
    dpms = ("hyprctl dispatch 'hl.dsp.dpms({action = \"%s\"})'" if dialect(ver) == "lua"
            else "hyprctl dispatch dpms %s")
    lines = ["general {", f"    lock_cmd = pidof hyprlock || hyprlock -c {RUN}/hypr/hyprlock.conf",
             "    before_sleep_cmd = loginctl lock-session", f"    after_sleep_cmd = {dpms % 'on'}", "}"]
    if s["lock_minutes"] > 0:
        lines += ["listener {", f"    timeout = {int(s['lock_minutes']) * 60}",
                  "    on-timeout = loginctl lock-session", "}"]
    if s["screen_off_minutes"] > 0:
        lines += ["listener {", f"    timeout = {int(s['screen_off_minutes']) * 60}",
                  f"    on-timeout = {dpms % 'off'}", f"    on-resume = {dpms % 'on'}", "}"]
    return "\n".join(lines) + "\n"


def write(path, text):
    """Write only when changed; True when it changed."""
    try:
        with open(path) as file:
            if file.read() == text:
                return False
    except OSError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".new", "w") as file:
        file.write(text)
    os.replace(path + ".new", path)
    return True


def generate(ver=None, look=None, settings=None):
    """Write every file. Returns the Hyprland configuration's path and the set of changed parts."""
    ver = ver or version()
    look = look or gsettings()
    settings = settings or load()
    values = tokens(look)
    kind = dialect(ver)
    main = os.path.join(RUN, "hypr", "hyprland." + ("lua" if kind == "lua" else "conf"))
    changed = set()
    if write(main, (lua if kind == "lua" else hyprlang)(settings, look, ver)):
        changed.add("hyprland")
    parts = {
        "waybar": [("xdg/waybar/config.jsonc", "waybar.jsonc"), ("xdg/waybar/style.css", "waybar.css")],
        "swaync": [("xdg/swaync/config.json", "swaync.json"), ("xdg/swaync/style.css", "swaync.css")],
        "fuzzel": [("xdg/fuzzel/fuzzel.ini", "fuzzel.ini")],
        "foot": [("xdg/foot/foot.ini", "foot.ini")],
        "hyprlock": [("hypr/hyprlock.conf", "hyprlock.conf")],
    }
    for part, files in parts.items():
        for target, template in files:
            if write(os.path.join(RUN, target), render(template, values)):
                changed.add(part)
    if write(os.path.join(RUN, "hypr", "hypridle.conf"), hypridle(settings, ver)):
        changed.add("hypridle")
    return main, changed


# Session daemon ------------------------------------------------------------------------

class Daemon:
    """Starts the bar, notifications, wallpaper and idle lock, and applies every change to
    Mesale's look or settings while the session runs."""

    def __init__(self):
        from gi.repository import Gio, GLib
        self.Gio, self.GLib = Gio, GLib
        self.children, self.pending, self.wallpaper = {}, None, None
        self.version = version()
        self.watched = []
        os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)   # so the files in them can be watched
        os.makedirs(HYPR, exist_ok=True)
        for schema, keys in (("org.gnome.desktop.interface", ["accent-color", "color-scheme", "cursor-theme",
                                                               "cursor-size"]),
                             ("org.gnome.desktop.background", ["picture-uri", "picture-uri-dark"]),
                             ("org.mesale.shell", ["theme-mode", "auto-switch", "light-hour", "dark-hour"])):
            source = Gio.SettingsSchemaSource.get_default()
            if source and source.lookup(schema, True):
                store = Gio.Settings.new(schema)
                for key in keys:
                    store.connect(f"changed::{key}", lambda *_: self.queue())
                self.watched.append(store)
                if schema == "org.mesale.shell":
                    self.shell = store
        for path in (SETTINGS, os.path.join(HYPR, "monitors.conf"), os.path.join(HYPR, "user.conf"),
                     os.path.join(HYPR, "user.lua")):
            monitor = Gio.File.new_for_path(path).monitor_file(Gio.FileMonitorFlags.NONE, None)
            monitor.connect("changed", lambda *_: self.queue())
            self.watched.append(monitor)
        GLib.timeout_add_seconds(60, self.tick)

    def run(self):
        self.apply_mode()
        generate(self.version)
        self.start_all()
        self.apply_wallpaper()
        self.GLib.MainLoop().run()

    def queue(self):
        if self.pending:
            self.GLib.source_remove(self.pending)
        self.pending = self.GLib.timeout_add(250, self.update)

    def tick(self):
        display = os.path.join(os.environ.get("XDG_RUNTIME_DIR", ""), os.environ.get("WAYLAND_DISPLAY", "-"))
        if not os.path.exists(display):   # the session ended
            self.stop_all()
            sys.exit(0)
        self.apply_mode()
        return True

    def apply_mode(self):
        """Light, dark or automatic, as Mesale Center sets it (the GNOME session does this in
        its shell extension)."""
        shell = getattr(self, "shell", None)
        if shell is None:
            return
        mode = shell.get_string("theme-mode")
        if mode == "auto":
            hour = self.GLib.DateTime.new_now_local().get_hour()
            light, dark = shell.get_int("light-hour"), shell.get_int("dark-hour")
            day = light == dark or (light <= hour < dark if light <= dark else hour >= light or hour < dark)
            mode = "light" if day else "dark"
        scheme = "prefer-dark" if mode == "dark" else "prefer-light"
        interface = self.Gio.Settings.new("org.gnome.desktop.interface")
        if interface.get_string("color-scheme") != scheme:
            interface.set_string("color-scheme", scheme)

    def update(self):
        self.pending = None
        self.apply_mode()
        look = gsettings()
        _, changed = generate(self.version, look)
        if "hyprland" in changed:
            run(["hyprctl", "reload"])
            run(["hyprctl", "setcursor", look["cursor"], str(look["cursor_size"])])
        if "waybar" in changed:
            self.restart("waybar")
        if "swaync" in changed:
            run(["swaync-client", "--reload-config"])
            run(["swaync-client", "--reload-css"])
        if "hypridle" in changed:
            self.restart("hypridle")
        self.apply_wallpaper(look)
        return False

    NAMES = ("waybar", "swaync", "hypridle")

    def start(self, name):
        try:
            self.children[name] = subprocess.Popen(command(name), start_new_session=True)
        except OSError as error:
            print(f"mesale: could not start {name}: {error}", file=sys.stderr)

    def restart(self, name):
        old = self.children.pop(name, None)
        if old:
            old.terminate()
            try:
                old.wait(5)
            except subprocess.TimeoutExpired:
                old.kill()
        self.start(name)

    def start_all(self):
        # Copies started without Mesale's configuration (a systemd or D-Bus activated one) go first
        run(["systemctl", "--user", "stop", "waybar.service", "swaync.service"])
        run(["pkill", "-x", "waybar"])
        run(["pkill", "-x", "swaync"])
        for name in self.NAMES:
            self.start(name)

    def stop_all(self):
        for child in list(self.children.values()) + ([self.wallpaper[1]] if self.wallpaper else []):
            child.terminate()

    def apply_wallpaper(self, look=None):
        path = (look or gsettings())["wallpaper"]
        if not path or not os.path.exists(path) or (self.wallpaper and self.wallpaper[0] == path):
            return
        old = self.wallpaper
        try:
            # The new picture first, then the old one goes: no flash of empty screen
            self.wallpaper = (path, subprocess.Popen(["swaybg", "-m", "fill", "-i", path], start_new_session=True))
        except OSError:
            return
        if old:
            self.GLib.timeout_add(800, lambda: old[1].terminate() and False)


def command(name):
    """Waybar reads only /etc/xdg, never XDG_CONFIG_DIRS, and SwayNC may be started by D-Bus:
    both get Mesale's files by path, unless the user keeps their own in ~/.config."""
    xdg = os.path.join(RUN, "xdg")
    if name == "waybar":
        own = any(os.path.exists(os.path.join(CONFIG, "waybar", f)) for f in ("config", "config.jsonc"))
        return ["waybar"] if own else ["waybar", "-c", f"{xdg}/waybar/config.jsonc", "-s", f"{xdg}/waybar/style.css"]
    if name == "swaync":
        own = os.path.exists(os.path.join(CONFIG, "swaync", "config.json"))
        return ["swaync"] if own else ["swaync", "-c", f"{xdg}/swaync/config.json", "-s", f"{xdg}/swaync/style.css"]
    return ["hypridle", "-c", os.path.join(RUN, "hypr", "hypridle.conf")]


def run(argv):
    try:
        subprocess.run(argv, capture_output=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        pass


# Small tools the key bindings and the bar use -----------------------------------------

def menu(prompt, items):
    done = subprocess.run(["fuzzel", "--dmenu", "--prompt", prompt + " ", "--lines", str(len(items))],
                          input="\n".join(items), capture_output=True, text=True)
    return done.stdout.strip()


def power():
    actions = {"Lock": ["loginctl", "lock-session"], "Suspend": ["systemctl", "suspend"],
               "Log out": ["loginctl", "terminate-session", os.environ.get("XDG_SESSION_ID", "")],
               "Restart": ["systemctl", "reboot"], "Shut down": ["systemctl", "poweroff"]}
    choice = menu("Power", list(actions))
    if choice in actions:
        run(actions[choice])


def screenshot(area):
    from datetime import datetime
    folder = os.path.join(subprocess.run(["xdg-user-dir", "PICTURES"], capture_output=True, text=True).stdout.strip()
                          or os.path.expanduser("~/Pictures"), "Screenshots")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, datetime.now().strftime("Screenshot %Y-%m-%d %H-%M-%S.png"))
    argv = ["grim"]
    if area:
        region = subprocess.run(["slurp"], capture_output=True, text=True).stdout.strip()
        if not region:
            return   # cancelled
        argv += ["-g", region]
    if subprocess.run(argv + [path]).returncode != 0:
        return
    with open(path, "rb") as file:
        subprocess.run(["wl-copy", "--type", "image/png"], stdin=file)
    run(["notify-send", "-i", path, "Screenshot taken", "Copied, and saved in Pictures"])


def clipboard():
    history = subprocess.run(["cliphist", "list"], capture_output=True, text=True).stdout
    if not history:
        return
    picked = subprocess.run(["fuzzel", "--dmenu", "--prompt", "Clipboard "], input=history,
                            capture_output=True, text=True).stdout
    if picked:
        data = subprocess.run(["cliphist", "decode"], input=picked.encode(), capture_output=True).stdout
        subprocess.run(["wl-copy"], input=data)


def main(argv):
    command = argv[1] if len(argv) > 1 else ""
    if command == "config":
        print(generate()[0])
    elif command == "daemon":
        Daemon().run()
    elif command == "power":
        power()
    elif command == "screenshot":
        screenshot(argv[2:] == ["area"])
    elif command == "clipboard":
        clipboard()
    else:
        print(__doc__.splitlines()[3], file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
