"""Regenerate the README screenshots in docs/   (usage: python tools/docs_screenshots.py)
Afterwards shrink them with PIL: Image.quantize(colors=256), save(optimize=True)."""
import pathlib, random
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent   # the repo

URL = (ROOT / "index.html").as_uri()
OUT = ROOT / "docs"; OUT.mkdir(exist_ok=True)
for f in OUT.glob("*.png"): f.unlink()

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"])
    pg = b.new_context(viewport={"width": 1000, "height": 860}, device_scale_factor=1.5, locale="zh-CN").new_page()
    pg.goto(URL); pg.wait_for_timeout(600)
    ev = pg.evaluate; kb = pg.keyboard
    W, H = ev("PB.W"), ev("PB.H")
    wrap = pg.locator("#wrap")
    def snap(n): wrap.screenshot(path=str(OUT / f"{n}.png"))
    def ui(name):
        p = ev(f"PB.ui('{name}')"); click(*p)
    def click(x, y):
        r = ev("(()=>{const r=document.getElementById('c').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
        pg.mouse.click(r[0] + x / W * r[2], r[1] + y / H * r[3])
    def wander(sec, seed):
        random.seed(seed)
        t = 0
        while t < sec * 1000:
            a = random.choice(["KeyW", "KeyA", "KeyS", "KeyD"]); d = random.randint(250, 550)
            kb.down(a); pg.wait_for_timeout(d); kb.up(a); t += d
            if random.random() < .15: kb.press("KeyE")
    pg.mouse.move(2, 2)
    snap("menu")
    # 2 players + 2 CPUs on the lake
    kb.press("Space"); pg.wait_for_timeout(200)
    kb.press("KeyD"); kb.press("KeyD"); kb.press("KeyD")           # P1 -> chick
    kb.press("Tab"); kb.press("Tab"); kb.press("Digit3")
    ui("stage:lake")
    pg.fill("#name1", "Mochi"); pg.fill("#name2", "Hana"); kb.press("Enter")
    pg.mouse.move(2, 2); pg.wait_for_timeout(300); snap("select")
    kb.press("KeyW"); kb.press("ArrowUp"); pg.wait_for_timeout(4300)
    ev("PB.players[1].x = PB.players[1].x")                         # P2 stays; CPUs roam
    wander(14, 3)
    ev("PB.spawnItem('slow'); PB.spawnItem('brush'); PB.spawnItem('bomb')")
    pg.wait_for_timeout(500); snap("gameplay")
    ev("PB.timeLeft = 10.2"); pg.wait_for_timeout(700)
    ev("PB.timeLeft = 3.97"); pg.wait_for_timeout(60); snap("last10")
    ev("PB.timeLeft = 0.2"); pg.wait_for_timeout(1800); snap("result")
    # skill showcase on meadow: 4 different characters each cast their skill
    kb.press("Escape"); pg.wait_for_timeout(100); click(416, 377); pg.wait_for_timeout(200)   # vs CPU
    ui("count:4"); ui("stage:meadow"); pg.wait_for_timeout(100)
    ev("PB.sel.slots[0].ch='rabbit'; PB.sel.slots[1].ch='cat'; PB.sel.slots[2].ch='pig'; PB.sel.slots[3].ch='chick'")
    kb.press("KeyW"); pg.wait_for_timeout(4300)
    ev("PB.players.forEach(p=>{ if(p.ai){ p.ai.pauseT=999; p.cd=999; } })")
    plan = [(0, 8, 9, 1, 0), (1, 20, 15, 1, 0), (2, 31, 8, 1, 0), (3, 30, 22, 1, 0), (0, 10, 22, 1, 0), (2, 20, 26, 1, 0)]
    for (i, cx, cy, dx, dy) in plan:
        ev(f"""(()=>{{const b=PB.board,p=PB.players[{i}]; p.x=b.BX+({cx}+.5)*b.CELL; p.y=b.BY+({cy}+.5)*b.CELL; p.cd=0; p.mdx={dx}; p.mdy={dy}; PB.useSkill(p); p.cd=999;}})()""")
        pg.wait_for_timeout(1500)
    snap("skills")
    kb.press("Escape")
    # stage with holes: cross, 4 players vs CPU
    pg.wait_for_timeout(100); click(416, 377); pg.wait_for_timeout(200)
    ui("count:4"); ui("stage:stones"); kb.press("Digit3"); pg.wait_for_timeout(100)
    kb.press("KeyW"); pg.wait_for_timeout(4300)
    wander(12, 9)
    snap("stages")
    kb.press("Escape"); pg.wait_for_timeout(100); click(416, 461); pg.wait_for_timeout(300)
    pg.mouse.move(2, 2); snap("settings")
    b.close()
print("ok", sorted(f.name for f in OUT.iterdir()))
