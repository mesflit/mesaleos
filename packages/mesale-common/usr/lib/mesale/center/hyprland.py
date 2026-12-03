"""Desktop page for the Hyprland session: windows, input, screen and the hardware tools.

Settings go to ~/.config/mesale/hyprland.json; the session applies them at once
(/usr/lib/mesale/hyprland/hypr.py). Look, Nitro and Features work as in GNOME.
"""
import os
import sys

from gi.repository import Adw, GLib, GObject, Gtk

from widgets import choice, group, link, slider, spawn

SESSION = "/usr/lib/mesale/hyprland"   # mesale-hyprland; only there when the feature is installed

LAYOUTS = [("dwindle", "Split in turn"), ("master", "One large, the rest stacked")]
MINUTES = [(0, "Never"), (2, "2 minutes"), (5, "5 minutes"), (10, "10 minutes"), (15, "15 minutes"),
           (30, "30 minutes"), (60, "1 hour")]
TOOLS = [("Displays", "Resolution, scale and arrangement", "nwg-displays"),
         ("Sound", "Outputs, inputs and volume per app", "pavucontrol"),
         ("Bluetooth", "Pair and connect devices", "blueman-manager"),
         ("Network", "Wi-Fi, VPN and wired connections", "nm-connection-editor"),
         ("Printers", "Add and manage printers", "system-config-printer")]
SHORTCUTS = [
    ("Super+Space", "Apps"), ("Super+Return", "Terminal"), ("Super+E", "Files"), ("Super+I", "Mesale Center"),
    ("Super+Q", "Close the window"), ("Super+F", "Fullscreen"), ("Super+T", "Float or tile the window"),
    ("Super+Arrows", "Move focus; with Shift, move the window"), ("Super+1 … 9", "Go to a workspace"),
    ("Super+Shift+1 … 9", "Move the window to a workspace"), ("Super+drag", "Move; right button resizes"),
    ("Super+V", "Clipboard history"), ("Super+N", "Notifications"), ("Super+L", "Lock"),
    ("Super+Escape", "Power"), ("Print", "Screenshot of an area; with Shift, the whole screen"),
]


def running():
    return bool(os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")) and os.path.exists(f"{SESSION}/hypr.py")


def session():
    if SESSION not in sys.path:
        sys.path.insert(0, SESSION)
    import hypr
    return hypr


class HyprlandPage(Adw.PreferencesPage):
    def __init__(self):
        super().__init__()
        self.hypr = session()
        self.values = self.hypr.load()
        for box in (self.windows_group(), self.input_group(), self.screen_group(), self.tools_group(),
                    self.shortcuts_group()):
            if box:
                self.add(box)

    def set(self, key, value):
        self.values[key] = value
        self.hypr.save(key, value)

    def switch(self, title, key, subtitle=None):
        row = Adw.SwitchRow(title=title, subtitle=subtitle, active=self.values[key])
        row.connect("notify::active", lambda r, _p: self.set(key, r.get_active()))
        return row

    def windows_group(self):
        v = self.values
        blur_size = slider("Blur strength", v["blur_size"], 2, 20, lambda n: self.set("blur_size", n))
        blur = self.switch("Blur", "blur", "Behind the bar, menus and see-through windows")
        blur.bind_property("active", blur_size, "sensitive", GObject.BindingFlags.SYNC_CREATE)
        return group("Windows", [
            slider("Gaps", v["gaps"], 0, 30, lambda n: self.set("gaps", n), "Space around windows"),
            slider("Rounded corners", v["rounding"], 0, 30, lambda n: self.set("rounding", n)),
            slider("Border", v["border"], 0, 6, lambda n: self.set("border", n), "In the accent colour"),
            blur, blur_size,
            slider("Inactive windows", v["opacity"], 70, 100, lambda n: self.set("opacity", n),
                   "Opacity in percent; below 100 the wallpaper shows through"),
            self.switch("Animations", "animations"),
            self.switch("Focus follows the pointer", "follow_mouse", "Otherwise click to focus"),
            choice("Layout", LAYOUTS, v["layout"], lambda value: self.set("layout", value)),
        ])

    def input_group(self):
        layout = Adw.EntryRow(title="Keyboard layouts", text=self.values["kb_layout"], show_apply_button=True)
        layout.set_tooltip_text("Comma separated, for example us,tr. Alt+Shift switches between them")
        layout.connect("apply", lambda row: self.set("kb_layout", row.get_text().replace(" ", "") or "us"))
        return group("Keyboard, mouse and touchpad", [
            layout,
            slider("Pointer speed", self.values["pointer_speed"], -100, 100,
                   lambda n: self.set("pointer_speed", n), "0 is normal", step=10),
            self.switch("Natural scrolling", "natural_scroll", "Content follows the fingers"),
            self.switch("Tap to click", "tap_to_click"),
        ])

    def screen_group(self):
        return group("Screen", [
            choice("Lock after", MINUTES, self.values["lock_minutes"], lambda n: self.set("lock_minutes", n)),
            choice("Turn the screen off after", MINUTES, self.values["screen_off_minutes"],
                   lambda n: self.set("screen_off_minutes", n)),
        ], "Wallpaper, colours and light or dark style are on the Look page")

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
