"""Build index.html: embed the open-source art (assets_final/) into src/game.html as data URIs,
so the game is a single HTML file that opens with a double-click."""
import base64
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
SRC = ROOT / "src" / "game.html"
OUT = ROOT / "index.html"
ART = ROOT / "assets_final"
CHARS = ["pig", "elephant", "rabbit", "chick", "penguin", "panda", "cat", "bear"]
FILES = {
    **{f"hero_{c}": f"hero_{c}.png" for c in CHARS},
    **{f"sp_{c}_{v}": f"sp_{c}_{v}.png" for c in CHARS for v in "fb"},
    **{f"icon_{k}": f"icon_{k}.png" for k in ("speed", "bomb", "freeze", "slow", "brush")},
    **{f"ab_{c}": f"ab_{c}.png" for c in CHARS},
    "tile_lock": "tile_lock.png",
    "tile_star": "tile_star.png",
    "tile_planks": "tile_planks.png",
    "floor_top": "floor_top.png",
    "floor_front": "floor_front.png",
    "wall_top": "wall_top.png",
    "wall_front": "wall_front.png",
    "hedge_top": "hedge_top.png",
    "hedge_front": "hedge_front.png",
    "rock": "rock.png",
    "water": "water.png",
    "bg": "bg.jpg",
    "deco_cloud1": "deco_cloud1.png",
    "deco_cloud2": "deco_cloud2.png",
}
CREDIT = ('Art: <a href="https://kenney.nl" target="_blank">Kenney</a> (CC0) · Icons: '
          '<a href="https://github.com/jdecked/twemoji" target="_blank">Twemoji</a> © Twitter, Inc &amp; contributors, '
          '<a href="https://creativecommons.org/licenses/by/4.0/" target="_blank">CC BY 4.0</a> (modified)')
MIME = {".png": "image/png", ".jpg": "image/jpeg"}

assets = {}
for key, name in FILES.items():
    f = ART / name
    assets[key] = f"data:{MIME[f.suffix]};base64," + base64.b64encode(f.read_bytes()).decode()

block = (
    "// @@ASSETS_BEGIN\n"
    f"const ASSETS = {json.dumps(assets)};\n"
    f"const CREDIT_TEXT = {json.dumps(CREDIT)};\n"
    "// @@ASSETS_END"
)
html = SRC.read_text(encoding="utf-8")
html, n = re.subn(r"// @@ASSETS_BEGIN.*?// @@ASSETS_END", lambda m: block, html, flags=re.S)
assert n == 1, "asset marker not found"
OUT.write_text(html, encoding="utf-8")
print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB)")
