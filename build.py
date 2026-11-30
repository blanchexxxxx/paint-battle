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
FILES = {
    "p1": "p1.png",
    "p2": "p2.png",
    "bg": "bg.jpg",
    "deco_cloud1": "deco_cloud1.png",
    "deco_cloud2": "deco_cloud2.png",
}
MIME = {".png": "image/png", ".jpg": "image/jpeg"}

assets = {}
for key, name in FILES.items():
    f = ART / name
    assets[key] = f"data:{MIME[f.suffix]};base64," + base64.b64encode(f.read_bytes()).decode()

block = (
    "// @@ASSETS_BEGIN\n"
    f"const ASSETS = {json.dumps(assets)};\n"
    'const CREDIT_TEXT = "Art: Kenney.nl (CC0)";\n'
    "// @@ASSETS_END"
)
html = SRC.read_text(encoding="utf-8")
html, n = re.subn(r"// @@ASSETS_BEGIN.*?// @@ASSETS_END", lambda m: block, html, flags=re.S)
assert n == 1, "asset marker not found"
OUT.write_text(html, encoding="utf-8")
print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB)")
