"""Desktop page for the measwm session: theme, windows, bar, input, screen and shortcuts.

Choices go to ~/.config/mesale/measwm.json and from there, at once, to the file measwm reads
(/usr/lib/mesale/measwm/settings.py); measwm applies them without a restart. The accent and the
pointer come from the Look page. Look, Nitro and Features work as in GNOME.
"""
import os
import sys

from gi.repository import Adw, GLib, GObject, Gtk

from widgets import choice, group, link, slider, spawn

SESSION = "/usr/lib/mesale/measwm"   # mesale-measwm; only there when the feature is installed

THEMES = [("horizon", "Horizon: glass, a floating bar, the night sky"),
          ("tiles", "Tiles: flat colour and a full-screen start screen")]
WIDTHS = [(0.333, "A third of the screen"), (0.5, "Half the screen"), (0.667, "Two thirds"), (1.0, "The whole screen")]
CENTER = [("never", "Scroll only as far as needed"), ("on-overflow", "Centre it when it does not fit"),
          ("always", "Always keep it centred")]
SCALES = [1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0]
CLOCKS = [("%H:%M", "24 hours"), ("%H:%M:%S", "24 hours with seconds"), ("%-I:%M %p", "12 hours")]
MINUTES = [(0, "Only before sleep"), (2, "2 minutes"), (5, "5 minutes"), (10, "10 minutes"), (15, "15 minutes"),
           (30, "30 minutes"), (60, "1 hour")]
TOOLS = [("Sound", "Outputs, inputs and volume per app", "pavucontrol"),
         ("Bluetooth", "Pair and connect devices", "blueman-manager"),
         ("Network", "Wi-Fi, VPN and wired connections", "nm-connection-editor"),
         ("Printers", "Add and manage printers", "system-config-printer")]
SHORTCUTS = [
    ("Super", "The menu: apps, windows, commands, sums"), ("Super+Return", "Terminal"),
    ("Super+Q", "Close the window"), ("Super+F", "Fullscreen"), ("Super+M", "Widen the column to the screen"),
    ("Super+R", "Next column width"), ("Super+V", "Float or tile the window"),
    ("Super+Arrows", "Move focus; with Shift, move the window"), ("Super+[ and ]", "Into or out of a column"),
    ("Super+1 … 9", "Go to a workspace"), ("Super+Shift+1 … 9", "Move the window to a workspace"),
    ("Super+drag", "Move a floating window"), ("Super+Shift+T", "Switch the theme for now"),
    ("Super+Escape", "Lock"), ("Print", "Screenshot to the clipboard; with Shift, an area"),
    ("Super+Shift+E", "Leave the session"),
]


def running():
    return "measwm" in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":") and os.path.exists(f"{SESSION}/settings.py")


def session():
    if SESSION not in sys.path:
        sys.path.insert(0, SESSION)
    import settings
    return settings


def own_config():
    config = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.exists(os.path.join(config, "measwm", "config.kdl"))


class MeaswmPage(Adw.PreferencesPage):
    def __init__(self):
        super().__init__()
        self.session = session()
        self.values = self.session.load()
        for box in (self.notice_group(), self.look_group(), self.windows_group(), self.bar_group(),
                    self.input_group(), self.displays_group(), self.screen_group(), self.tools_group(), self.shortcuts_group()):
            if box:
                self.add(box)

    def set(self, key, value):
        self.values[key] = value
        try:
            self.session.save(key, value)
        except OSError as error:
            print(f"Mesale Center: measwm: {error}")

    def switch(self, title, key, subtitle=None):
        row = Adw.SwitchRow(title=title, subtitle=subtitle, active=self.values[key])
        row.connect("notify::active", lambda r, _p: self.set(key, r.get_active()))
        return row

    def notice_group(self):
        if not own_config():
            return None
        return group("Your own configuration", [Adw.ActionRow(
            title="~/.config/measwm/config.kdl is in use",
            subtitle="It replaces Mesale's, so the settings here apply only where it includes "
                     "~/.config/mesale/measwm.kdl: add include \"~/.config/mesale/measwm.kdl\" at its end")])

    def look_group(self):
        return group("Theme", [
            choice("Theme", THEMES, self.values["theme"], lambda value: self.set("theme", value)),
            self.switch("Blur behind the menu", "blur", "One quick copy when the menu opens"),
        ], "The accent colour and the pointer follow the Look page")

    def windows_group(self):
        v = self.values
        duration = slider("Animation length", v["animation_ms"], 60, 400,
                          lambda n: self.set("animation_ms", n), "In milliseconds", step=10)
        animations = self.switch("Animations", "animations")
        animations.bind_property("active", duration, "sensitive", GObject.BindingFlags.SYNC_CREATE)
        return group("Windows", [
            slider("Gaps", v["gaps"], 0, 40, lambda n: self.set("gaps", n), "Space around windows"),
            slider("Border", v["border"], 0, 8, lambda n: self.set("border", n), "Around the focused window, in the accent"),
            choice("New windows", WIDTHS, v["column_width"], lambda value: self.set("column_width", value),
                   "Each window opens in a column of its own this wide"),
            choice("The focused column", CENTER, v["center"], lambda value: self.set("center", value)),
            animations, duration,
            self.switch("Focus follows the pointer", "focus_follows_mouse", "Otherwise click to focus"),
            self.switch("X11 apps", "xwayland", "Through xwayland-satellite, when it is installed"),
        ])

    def bar_group(self):
        return group("Bar", [
            self.switch("Show the bar", "bar"),
            choice("Clock", CLOCKS, self.values["clock"], lambda value: self.set("clock", value)),
        ])

    def input_group(self):
        v = self.values
        layout = Adw.EntryRow(title="Keyboard layouts", text=v["kb_layout"], show_apply_button=True)
        layout.set_tooltip_text("Comma separated, for example us,tr")
        layout.connect("apply", lambda row: self.set("kb_layout", row.get_text().replace(" ", "") or "us"))
        options = Adw.EntryRow(title="Keyboard options", text=v["kb_options"], show_apply_button=True)
        options.set_tooltip_text("XKB options, for example grp:alt_shift_toggle to switch layouts with Alt+Shift")
        options.connect("apply", lambda row: self.set("kb_options", row.get_text().replace(" ", "")))
        return group("Keyboard, mouse and touchpad", [
            layout, options,
            slider("Repeat delay", v["repeat_delay"], 150, 1000, lambda n: self.set("repeat_delay", n),
                   "Milliseconds before a held key repeats", step=25),
            slider("Repeat rate", v["repeat_rate"], 10, 80, lambda n: self.set("repeat_rate", n), "Keys per second"),
            slider("Pointer speed", v["pointer_speed"], -100, 100,
                   lambda n: self.set("pointer_speed", n), "0 is normal", step=10),
            self.acceleration_row(),
            self.switch("Natural scrolling", "natural_scroll", "Content follows the fingers"),
            self.switch("Tap to click", "tap_to_click"),
            self.switch("Ignore the touchpad while typing", "disable_while_typing"),
        ])

    def acceleration_row(self):
        row = Adw.SwitchRow(title="Pointer acceleration", subtitle="Faster hand movements go further",
                            active=not self.values["pointer_flat"])
        row.connect("notify::active", lambda r, _p: self.set("pointer_flat", not r.get_active()))
        return row

    def displays_group(self):
        outputs = {o["name"]: o for o in self.session.outputs_now()}
        saved = self.values["outputs"]
        names = sorted(set(outputs) | {n for n, o in saved.items() if isinstance(o, dict) and o.get("off")})
        rows = []
        for name in names:
            now = outputs.get(name)
            mine = dict(saved.get(name) or {})
            title = f"{now['make']} {now['model']} ({name})" if now else name
            if len(names) > 1:
                on = Adw.SwitchRow(title=title, subtitle="On", active=not mine.get("off"))
                on.connect("notify::active", lambda r, _p, n=name: self.set_output(n, "off", not r.get_active()))
                rows.append(on)
            if not now:
                continue
            scales = [(0, "Automatic")] + [(s, f"{round(s * 100)} %") for s in SCALES]
            rows.append(choice(f"Scale of {name}" if len(names) > 1 else "Scale", scales, mine.get("scale") or 0,
                               lambda v, n=name: self.set_output(n, "scale", v), "Larger text and controls"))
            modes = [("", "Best")] + [(self.session.mode_text(m), f"{m[0]} × {m[1]}, {m[2] / 1000:.0f} Hz")
                                      for m in now.get("modes", [])]
            rows.append(choice(f"Resolution of {name}" if len(names) > 1 else "Resolution", modes, mine.get("mode", ""),
                               lambda v, n=name: self.set_output(n, "mode", v)))
        return group("Displays", rows, "Changes apply at once")

    def set_output(self, name, key, value):
        outputs = {n: dict(o) for n, o in self.values["outputs"].items() if isinstance(o, dict)}
        outputs.setdefault(name, {})[key] = value
        if key == "off" and value and sum(1 for o in self.session.outputs_now()
                                          if not outputs.get(o["name"], {}).get("off")) == 0:
            return   # the last display stays on
        self.set("outputs", outputs)

    def screen_group(self):
        return group("Screen", [
            choice("Lock after", MINUTES, self.values["lock_minutes"], lambda n: self.set("lock_minutes", n),
                   "Also before the computer sleeps"),
        ], "Wallpaper, accent and pointer are on the Look page")

    def tools_group(self):
        rows = [link(title, subtitle, lambda command=command: spawn([command]))
                for title, subtitle, command in TOOLS if GLib.find_program_in_path(command)]
        return group("Hardware", rows)

    def shortcuts_group(self):
        rows = []
        for keys, action in SHORTCUTS:
            row = Adw.ActionRow(title=action)
            row.add_suffix(Gtk.Label(label=keys, css_classes=["dim-label"]))
            rows.append(row)
        return group("Shortcuts", rows)
