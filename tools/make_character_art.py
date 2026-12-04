"""Turn the three.js renders of Kenney "Cube Pets" (CC0) into game assets:
hero_<ch>.png  full-body portrait (cropped, 300 px tall max)   -> select screen / HUD / result
sp_<ch>_f.png / sp_<ch>_b.png  144 px in-game sprites seen from the board camera (front / back), fixed anchor
Colours are softened (lower saturation) to match the pastel look of the game."""
import pathlib, sys, colorsys
from PIL import Image, ImageEnhance, ImageFilter, ImageChops

SRC = pathlib.Path(sys.argv[1]); OUT = pathlib.Path(sys.argv[2])
MAP = {"pig": "pig", "elephant": "elephant", "rabbit": "bunny", "chick": "chick",
       "penguin": "penguin", "panda": "panda", "cat": "cat", "bear": "polar"}
SAT, WHITE = 0.84, 0.03

def soften(im):
    r, g, b, a = im.split()
    rgb = Image.merge("RGB", (r, g, b))
    rgb = ImageEnhance.Color(rgb).enhance(SAT)
    rgb = Image.blend(rgb, Image.new("RGB", rgb.size, (255, 255, 255)), WHITE)
    return Image.merge("RGBA", (*rgb.split(), a))

def grow(a, px, blur):
    return a.filter(ImageFilter.MaxFilter(px * 2 + 1)).filter(ImageFilter.GaussianBlur(blur))

def outline(im, white, dark, color):
    """sticker-like rim: a white edge, then a thin soft dark edge, so every character reads on every paint colour"""
    a = im.split()[3]
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    if dark:
        rim = Image.new("RGBA", im.size, color[:3] + (0,)); rim.putalpha(grow(a, white + dark, dark * .3).point(lambda v: int(v * color[3] / 255)))
        out = Image.alpha_composite(out, rim)
    if white:
        rim = Image.new("RGBA", im.size, (255, 255, 255, 0)); rim.putalpha(grow(a, white, 1.2))
        out = Image.alpha_composite(out, rim)
    return Image.alpha_composite(out, im)

for ch, model in MAP.items():
    hero = soften(Image.open(SRC / f"{model}_hero.png").convert("RGBA"))
    hero = outline(hero, 0, 4, (86, 78, 104, 150))
    hero = hero.crop(hero.getbbox())
    k = 0.52                                             # same scale for everyone: relative sizes are kept
    hero = hero.resize((round(hero.width * k), round(hero.height * k)), Image.LANCZOS)
    hero.save(OUT / f"hero_{ch}.png", optimize=True)
    for v, tag in (("front", "f"), ("back", "b")):
        sp = soften(Image.open(SRC / f"{model}_{v}.png").convert("RGBA"))
        sp = outline(sp, 13, 7, (62, 56, 84, 190))
        sp = sp.resize((144, 144), Image.LANCZOS)
        sp.save(OUT / f"sp_{ch}_{tag}.png", optimize=True)
    print(ch, hero.size, (OUT / f"hero_{ch}.png").stat().st_size, (OUT / f"sp_{ch}_f.png").stat().st_size)
