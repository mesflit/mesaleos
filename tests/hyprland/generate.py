"""The Hyprland session writes a configuration for every Hyprland dialect, and the app
configurations are complete. Run: python3 tests/hyprland/generate.py (nix flake check does)."""
import json
import os
import re
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "packages/mesale-desktop/usr/lib/mesale/center"))
sys.path.insert(0, os.path.join(ROOT, "packages/mesale-hyprland/usr/lib/mesale/hyprland"))
import hypr  # noqa: E402

hypr.TEMPLATES = os.path.join(ROOT, "packages/mesale-hyprland/usr/share/mesale/hyprland")
hypr.HYPR = hypr.SETTINGS = "/nonexistent"
LOOK = {"dark": True, "accent": "purple", "wallpaper": "/usr/share/backgrounds/mesale/night.jpg",
        "cursor": "Bibata-Modern-Ice", "cursor_size": 24}
EXPECT = {(0, 47, 0): "windowrulev2 = float", (0, 50, 0): "workspace_swipe = true",
          (0, 52, 0): "gesture = 3, horizontal, workspace", (0, 54, 0): "match:namespace",
          (0, 57, 0): "hl.layer_rule("}

for ver, marker in EXPECT.items():
    with tempfile.TemporaryDirectory() as run:
        hypr.RUN = run
        for dark in (False, True):
            main, _ = hypr.generate(ver, dict(LOOK, dark=dark), hypr.load())
        text = open(main).read()
        assert main.endswith(".lua" if ver >= (0, 55, 0) else ".conf"), main
        assert marker in text, (ver, marker)
        assert "tap-to-click" not in text if ver >= (0, 55, 0) else "tap-to-click" in text, ver
        waybar = open(os.path.join(run, "xdg/waybar/config.jsonc")).read()
        json.loads(re.sub(r"^\s*//.*$", "", waybar, flags=re.M))
        json.loads(open(os.path.join(run, "xdg/swaync/config.json")).read())
        for folder, _, files in os.walk(run):
            for name in files:
                if name.startswith("hyprland."):
                    continue   # wpctl's @DEFAULT_AUDIO_SINK@ is not a token
                left = re.findall(r"@[A-Z0-9_]+@", open(os.path.join(folder, name)).read())
                assert not left, (name, left)
print("hyprland: every dialect generates")
