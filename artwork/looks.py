"""Wallpaper looks. Add an entry here and to the installer's packagechooser_look.conf."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Look:
    name: str
    dark: bool
    seed: int
    sky: tuple      # top, horizon
    cloud: tuple    # shadow, middle, light
    sun: tuple      # position, 0..1
    sun_color: str
    stars: bool = False
    style: str = "glass"   # glass (glass.py), aero (aero.py), clouds (clouds.py) or a scene in scenes.py
    glass: tuple = ()      # tints of the glass panes, or the scene's palette
    accent: str = "blue"   # GNOME accent colour picked with the look
    options: frozenset = frozenset()   # extras a scene draws, listed in scenes.py


def o(*names):
    return frozenset(names)


LOOKS = {
    "day": Look("Day", False, 4, ("#dce6fb", "#f4ecf8"), ("#9db9dc", "#e6f0fb", "#ffffff"), (.74, .10), "#fff3d6",
                glass=("#a9c2f3", "#c3cff8", "#9fbcef", "#d2dcfb", "#b9b6ef")),
    "dawn": Look("Dawn", False, 9, ("#e4e2fa", "#fbe3dc"), ("#b9a3cf", "#f9cfcb", "#fff6ec"), (.22, .62), "#ffe0b0",
                 glass=("#f6cfc6", "#d9c8f3", "#f3dcc8", "#c6c9f5", "#efc3d6")),
    "mist": Look("Mist", False, 41, ("#e3e8ee", "#f3f4f7"), ("#b9c5d1", "#e4eaf0", "#ffffff"), (.50, .10), "#ffffff",
                 glass=("#c8d2de", "#d9dde8", "#bfc9d8", "#dcd6e4", "#cfd9e2")),
    "dusk": Look("Dusk", True, 17, ("#1d2152", "#5a3a6e"), ("#473a70", "#a2678f", "#ffc09a"), (.70, .66), "#ffb883",
                 glass=("#6a4f8e", "#a0628c", "#e08a7d", "#4f4a8e", "#c4799a")),
    "night": Look("Night", True, 23, ("#060a1a", "#17224a"), ("#17234a", "#2a3f70", "#7f95c8"), (.78, .14), "#b9cbff",
                  stars=True, glass=("#22346a", "#2e4682", "#1c2a5c", "#3a4f92", "#283a75")),
    "aero": Look("Aero", False, 31, ("#0f6fe0", "#aeeaff"), ("#8fb8e6", "#e8f4ff", "#ffffff"), (.80, .16), "#fffbe8",
                 style="aero", accent="teal"),
    "sakura": Look("Sakura", False, 52, ("#fde4ee", "#fff2ea"), ("#e7a9c0", "#fbd9e4", "#ffffff"), (.30, .12), "#fff0f4",
                   glass=("#f6b8cc", "#fbd0dc", "#e9a6c3", "#f8c9d6", "#ffd9e0"), accent="pink"),
    "mint": Look("Mint", False, 61, ("#dff5ee", "#f2fbf4"), ("#9fd4c0", "#dff3ea", "#ffffff"), (.68, .12), "#f4fff8",
                 glass=("#a9e3cf", "#c4eedb", "#9ad8c8", "#d2f2e2", "#b7e6d9"), accent="green"),
    "cumulus": Look("Cumulus", False, 7, ("#5d9ce6", "#d8ebfb"), ("#8aa7c9", "#e5eef8", "#ffffff"), (.72, .18), "#fff6dc",
                    style="clouds", accent="blue"),
    # Block lands
    "blocks": Look("Blocks", False, 101, ("#7fb6ff", "#cfe6ff"), ("#d9e6f5", "#e9f1fb", "#ffffff"), (.80, .14), "#fff6c4",
                   style="blocks", accent="green", options=o("trees"),
                   glass=("#5fae3e", "#8a5a36", "#7d7d80", "#4fd2e0", "#3c6fe0", "#6b4a2b", "#3f8f2e")),
    "block-night": Look("Block Night", True, 102, ("#070b22", "#1d2b5a"), ("#2a3560", "#3b4a7a", "#56669a"), (.22, .16),
                        "#e8ecff", stars=True, style="blocks", accent="purple", options=o("trees"),
                        glass=("#2f5e2a", "#4a3220", "#3f4150", "#7be0ff", "#1d2f6b", "#3a2816", "#244d1f")),
    "magma": Look("Magma", True, 103, ("#1a0507", "#5a1410"), ("#3a1010", "#5a1a16", "#7a2a20"), (.70, .18), "#ffb060",
                  style="blocks", accent="red", options=o("lava"),
                  glass=("#7a1c1c", "#4e1414", "#3a2a2a", "#ffcf4a", "#ff6a1a", "#2a1010", "#5a1818")),
    # Foggy woods
    "fog-trial": Look("Fog Trial", True, 111, ("#0a0d14", "#3a4250"), ("#1c2028", "#8a94a4", "#c8d0dc"), (.68, .22), "#e8ecf2",
                      style="woods", accent="red", glass=("#07080c", "#a01818")),
    "ember-woods": Look("Ember Woods", True, 112, ("#120806", "#4a1c10"), ("#2a120c", "#6a3424", "#c06a3a"), (.30, .25),
                        "#ffcf9a", style="woods", accent="orange", options=o("embers"), glass=("#0a0503", "#ff6a1a")),
    "hollow-moon": Look("Hollow Moon", True, 113, ("#05060f", "#232a48"), ("#141a30", "#5a6488", "#a8b4d8"), (.50, .20),
                        "#f2f4ff", stars=True, style="woods", accent="slate", glass=("#04050a", "#4a5aa8")),
    # Neon cities
    "neon-city": Look("Neon City", True, 121, ("#0c0420", "#ff3f8e"), ("#1a0a30", "#3a1450", "#ff9ad0"), (.55, .42), "#ffe15a",
                      stars=True, style="neon", accent="pink",
                      glass=("#ff2f9a", "#3ff0ff", "#ff5ad0", "#00e5ff", "#12061f")),
    "synthwave": Look("Synthwave", True, 122, ("#1a0838", "#ff7a3c"), ("#2a1048", "#5a2068", "#ffb07a"), (.50, .44), "#fff27a",
                      stars=True, style="neon", accent="orange",
                      glass=("#ff3c7a", "#ffb03c", "#ff6ab0", "#ff4fd8", "#1a0828")),
    "acid-rain": Look("Acid Rain", True, 123, ("#020a0a", "#1c5a48"), ("#0a1a18", "#1a3a34", "#8affd0"), (.30, .44), "#d4ff5a",
                      style="neon", accent="green", options=o("rain"),
                      glass=("#3aff9a", "#c8ff3a", "#3affe0", "#2affb0", "#04100e")),
    # Peaks
    "winter": Look("Winter", False, 131, ("#a9c8ec", "#eef4fb"), ("#b8c8dc", "#dde8f4", "#ffffff"), (.70, .16), "#ffffff",
                   style="peaks", accent="blue", options=o("snow", "snowfall"),
                   glass=("#9fb3cc", "#7f97b6", "#5f7a9c", "#4a6286")),
    "aurora": Look("Aurora", True, 132, ("#030814", "#0f2a3a"), ("#3affb0", "#8a5aff", "#e8f2ff"), (.80, .14), "#dfe8ff",
                   stars=True, style="peaks", accent="teal", options=o("snow", "aurora"),
                   glass=("#1a2a40", "#13203a", "#0d1830", "#081024")),
    "dunes": Look("Dunes", False, 133, ("#f0b77a", "#fde8c4"), ("#e0a070", "#f8d8b0", "#fff4e0"), (.62, .30), "#fff2c8",
                  style="peaks", accent="orange", options=o("dunes"),
                  glass=("#e8b480", "#dd9c62", "#cf8650", "#bf7040")),
    "highlands": Look("Highlands", False, 134, ("#8fb8d8", "#e6eef0"), ("#a8b8c0", "#d8e2e6", "#ffffff"), (.25, .18), "#fff8e0",
                      style="peaks", accent="green", glass=("#7fa49a", "#5f8e6a", "#4a7a4a", "#3a6a36")),
    # Sea
    "summer": Look("Summer", False, 141, ("#3fa6f0", "#d8f2ff"), ("#bcd8ee", "#e8f4fc", "#ffffff"), (.68, .20), "#fffbe0",
                   style="sea", accent="yellow", options=o("palms"),
                   glass=("#3cc0d8", "#0a7aa8", "#f2dca8", "#163a2a")),
    "sunset-sea": Look("Sunset Sea", True, 142, ("#2a1a4a", "#ff9a5a"), ("#5a3060", "#d07080", "#ffd0a0"), (.55, .52), "#ffd27a",
                       style="sea", accent="orange", options=o("palms"),
                       glass=("#c06070", "#2a1a40", "#a07060", "#140a1a")),
    "lagoon": Look("Lagoon", False, 143, ("#6ac8e8", "#effaff"), ("#c0e0ee", "#e8f6fc", "#ffffff"), (.30, .16), "#ffffff",
                   style="sea", accent="teal", glass=("#5fe0d8", "#17a0b0", "#fbefd0", "#1a4a3a")),
    # Dreamscapes
    "dreamcore": Look("Dreamcore", False, 151, ("#bfe3ff", "#ffe6f4"), ("#e0c8f0", "#f6eaff", "#ffffff"), (.50, .45), "#fff6fb",
                      style="dream", accent="purple", options=o("rainbow", "door"),
                      glass=("#ffffff", "#f0c8e8", "#a8e0ff", "#fffaf0", "#ffb8d8", "#b8f0ff", "#e8c8ff")),
    "liminal-pool": Look("Liminal Pool", False, 152, ("#d8f0f4", "#f4fbfb"), ("#c8e0e4", "#e8f4f6", "#ffffff"), (.50, .40),
                         "#ffffff", style="dream", accent="teal", options=o("pool"),
                         glass=("#e8f6f8", "#d0eef2", "#6ad8e8", "#ffffff", "#c8f4ff")),
    "cotton-candy": Look("Cotton Candy", False, 153, ("#ffc4e4", "#c8e8ff"), ("#f0b8e0", "#ffe0f2", "#ffffff"), (.30, .40),
                         "#fff4fa", style="dream", accent="pink", options=o("rainbow"),
                         glass=("#ffd8ee", "#d8ecff", "#b8e8ff", "#ffffff", "#ffb8e0", "#c8b8ff")),
    "void-dream": Look("Void Dream", True, 154, ("#0a0618", "#3a2458"), ("#2a1a48", "#5a4080", "#b8a0e8"), (.50, .45), "#e8d8ff",
                       stars=True, style="dream", accent="purple", options=o("door"),
                       glass=("#1a1030", "#2a1a48", "#4a3a88", "#f0e8ff", "#a080ff", "#60e0ff")),
    # Space
    "nebula": Look("Nebula", True, 161, ("#02030a", "#0a0820"), ("#000000", "#000000", "#000000"), (.80, .78), "#ffffff",
                   style="space", accent="purple", options=o("rings"),
                   glass=("#6a2aa8", "#1a6ab8", "#e0b080", "#a06a40", "#8ac8ff")),
    "eclipse": Look("Eclipse", True, 162, ("#000000", "#05060c"), ("#000000", "#000000", "#000000"), (.50, .45), "#ffe8c0",
                    style="space", accent="yellow", options=o("eclipse"),
                    glass=("#3a1a5a", "#1a2a5a", "#101010", "#101010", "#ffffff")),
    # Cobalt skies (cosmos.py)
    "cobalt": Look("Cobalt", True, 181, ("#05041a", "#2b1dd6"), ("#000000", "#000000", "#000000"), (.62, .46), "#f6f6ff",
                   style="cosmos", accent="blue", options=o("eclipse", "beam"),
                   glass=("#05041a", "#2b1dd6", "#b9bdf0", "#f6f6ff", "#e8a84a")),
    "neutron": Look("Neutron", True, 182, ("#04031a", "#1e168f"), ("#000000", "#000000", "#000000"), (.50, .48), "#f6f6ff",
                    style="cosmos", accent="blue", options=o("crystal"),
                    glass=("#04031a", "#1e168f", "#8c90c8", "#f2f2fa", "#e8a84a")),
    "star-chart": Look("Star Chart", False, 183, ("#f4f4fb", "#2b1dd6"), ("#000000", "#000000", "#000000"), (.40, .5),
                       "#ffffff", style="cosmos", accent="blue", options=o("chart"),
                       glass=("#0c0a3a", "#2b1dd6", "#d6d8f2", "#f7f7fc", "#e8a84a")),
    "white-plain": Look("White Plain", True, 184, ("#06041e", "#3324e0"), ("#000000", "#000000", "#000000"), (.7, .34),
                        "#f6f6ff", style="cosmos", accent="blue", options=o("horizon"),
                        glass=("#06041e", "#3324e0", "#c4c7f2", "#fbfbff", "#e8a84a")),
    # Anime skies (anime.py)
    "afterglow": Look("Afterglow", False, 171, ("#2f63c8", "#ffd7a0"), ("#c98a8a", "#ffc9a8", "#fff6ea"), (.74, .64), "#fff0c8",
                      style="anime", accent="orange", options=o("wires", "town"),
                      glass=("#7aa6ee", "#1d1e33", "#ffd27a", "#ffffff")),
    "cloud-tower": Look("Cloud Tower", False, 172, ("#1159d8", "#cdeeff"), ("#8fb0dc", "#dfeaf8", "#ffffff"), (.86, .14), "#fffbe8",
                        style="anime", accent="blue", options=o("wires"),
                        glass=("#4f9cf6", "#24304a", "#ffffff", "#ffffff")),
    "petal-wind": Look("Petal Wind", False, 173, ("#5aa8f0", "#fde9f2"), ("#d6a8c8", "#f4e2ee", "#ffffff"), (.22, .16), "#fff6fb",
                       style="anime", accent="pink", options=o("petals"),
                       glass=("#9cccf6", "#3a2a40", "#ffffff", "#ffb7cf")),
    "starfall": Look("Starfall", True, 174, ("#0a1036", "#f0908a"), ("#4a3a78", "#a0709a", "#ffc2a8"), (.30, .70), "#ffd2a0",
                     stars=True, style="anime", accent="purple", options=o("meteors", "town"),
                     glass=("#4a3a8a", "#120d24", "#ffd38a", "#ffffff")),
    "moonlit-roofs": Look("Moonlit Roofs", True, 175, ("#040a24", "#2a4a8a"), ("#1c2a5a", "#3a5490", "#a8c4ff"), (.78, .2),
                          "#eef3ff", stars=True, style="anime", accent="blue", options=o("moon", "town", "wires"),
                          glass=("#14246a", "#060914", "#ffcf7a", "#ffffff")),
}
