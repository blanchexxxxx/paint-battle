"""Turn the three.js renders of Kenney "Platformer Kit" (CC0) models into board textures:
floor_top / floor_front (floor tile + side of the slab), wall_top / wall_front (brick wall),
tile_planks (wooden "hard" floor tile), tile_lock / tile_star (3D markers). Colours are softened to the pastel palette."""
import pathlib, sys
from PIL import Image, ImageEnhance, ImageFilter
SRC = pathlib.Path(sys.argv[1]); OUT = pathlib.Path(sys.argv[2])
def soften(im, sat, white):
    r, g, b, a = im.convert("RGBA").split()
    rgb = ImageEnhance.Color(Image.merge("RGB", (r, g, b))).enhance(sat)
    rgb = Image.blend(rgb, Image.new("RGB", rgb.size, (255, 255, 255)), white)
    return Image.merge("RGBA", (*rgb.split(), a))
def rim(im, px, color):
    a = im.split()[3]
    grown = a.filter(ImageFilter.MaxFilter(px * 2 + 1)).filter(ImageFilter.GaussianBlur(px * .35))
    r = Image.new("RGBA", im.size, color[:3] + (0,)); r.putalpha(grown.point(lambda v: int(v * color[3] / 255)))
    return Image.alpha_composite(r, im)
def save(im, name, size):
    im.resize(size, Image.LANCZOS).save(OUT / f"{name}.png", optimize=True); print(name, size, (OUT / f"{name}.png").stat().st_size)
save(soften(Image.open(SRC / "floor_top.png"), .7, .0), "floor_top", (128, 128))
save(soften(Image.open(SRC / "floor_front.png"), .5, .16), "floor_front", (128, 64))
save(soften(Image.open(SRC / "brick_top.png"), .5, .36), "wall_top", (96, 96))
save(ImageEnhance.Brightness(soften(Image.open(SRC / "brick_front.png"), .58, .06)).enhance(.9), "wall_front", (96, 96))
save(soften(Image.open(SRC / "planks_top.png"), .5, .3), "tile_planks", (128, 128))
for n in ("lock", "star"):
    im = rim(soften(Image.open(SRC / f"{n}_iso.png"), .82, .04), 6, (86, 78, 104, 150)); im = im.crop(im.getbbox())
    s = 128 / max(im.size); save(im, f"tile_{n}", (round(im.width * s), round(im.height * s)))
