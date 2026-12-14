"""Turn the three.js renders of Kenney "Platformer Kit" (CC0) models into board textures:
floor_top / floor_front (floor tile + side of the slab), wall_top / wall_front (brick wall = high wall),
hedge (atlas of 2x2-cell hedge blocks = low wall), rock (2x2-cell rock sprite), tile_planks (wooden "hard" floor tile),
tile_lock / tile_star (3D markers), plus the water tile from Kenney "Map Pack" (CC0). Colours are softened to the pastel palette.
usage: python make_props.py <render_dir> <out_dir> [--map "<Map Pack>/PNG"] [name ...]
(give output names to rebuild only those files; water needs --map)"""
import pathlib, sys
from PIL import Image, ImageEnhance, ImageFilter
args = sys.argv[1:]; MAP = None
if "--map" in args: k = args.index("--map"); MAP = pathlib.Path(args[k + 1]); del args[k:k + 2]
SRC = pathlib.Path(args[0]); OUT = pathlib.Path(args[1]); ONLY = set(args[2:])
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
    if ONLY and name not in ONLY: return
    im.resize(size, Image.LANCZOS).save(OUT / f"{name}.png", optimize=True); print(name, size, (OUT / f"{name}.png").stat().st_size)
want = lambda name: not ONLY or name in ONLY
if want("floor_top"): save(soften(Image.open(SRC / "floor_top.png"), .7, .0), "floor_top", (128, 128))
if want("floor_front"): save(soften(Image.open(SRC / "floor_front.png"), .5, .16), "floor_front", (128, 64))
# high-wall top: the brick's front face turned 90° (the brick seen from above is one flat slab, and lit from the
# side it turns into a gradient that bands when tiled); lighter than the front faces, as tops catch the light
if want("wall_top"): save(soften(Image.open(SRC / "brick_front.png").rotate(90), .55, .16), "wall_top", (96, 96))
if want("wall_front"): save(ImageEnhance.Brightness(soften(Image.open(SRC / "brick_front.png"), .58, .06)).enhance(.9), "wall_front", (96, 96))
# low wall: the 11 hedge blocks side by side, in the order of HEDGE_FRAMES in src/game.html; each frame 126 x 180 px
# (45 px per cell), the block's ground centre at the frame centre. No rim: blocks must join without a line.
HEDGE_FRAMES = ["hS", "hL", "hM", "hR", "vT", "vM", "vB", "cNE", "cNW", "cWS", "cES"]
if want("hedge"):
    fw, fh = 126, 180
    atlas = Image.new("RGBA", (fw * len(HEDGE_FRAMES), fh), (0, 0, 0, 0))
    for k, n in enumerate(HEDGE_FRAMES):
        im = Image.open(SRC / f"hedge_{n}.png"); assert im.size == (fw, fh), im.size   # rendered at size: resampling
        atlas.alpha_composite(soften(im, .5, .12), (k * fw, 0))                   # rings at the cut edges = seams
    save(atlas, "hedge", atlas.size)
if want("tile_planks"): save(soften(Image.open(SRC / "planks_top.png"), .5, .3), "tile_planks", (128, 128))
for n in ("lock", "star"):
    if not want(f"tile_{n}"): continue
    im = rim(soften(Image.open(SRC / f"{n}_iso.png"), .82, .04), 6, (86, 78, 104, 150)); im = im.crop(im.getbbox())
    s = 128 / max(im.size); save(im, f"tile_{n}", (round(im.width * s), round(im.height * s)))
if want("rock"):                                   # rock pile, board camera; drawn over a 2x2-cell footprint
    im = rim(soften(Image.open(SRC / "rocks_iso.png"), .6, .24), 6, (86, 78, 104, 130)); im = im.crop(im.getbbox())
    s = 160 / max(im.size); save(im, "rock", (round(im.width * s), round(im.height * s)))
if want("water") and MAP:                          # seamless rippled water tile, desaturated and lightened
    save(soften(Image.open(MAP / "mapTile_187.png"), .45, .3), "water", (64, 64))
