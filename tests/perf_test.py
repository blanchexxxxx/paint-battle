"""Frame cost with a fully painted 40x30 board and 4 players (opens a real browser window).
usage: python tests/perf_test.py"""
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent   # the repo
URL = (ROOT / "index.html").as_uri()
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=False); pg = b.new_page(viewport={"width":1000,"height":860}); pg.goto(URL); pg.wait_for_timeout(500)
    pg.keyboard.press("Space"); pg.wait_for_timeout(100)
    pg.evaluate("PB.sel.count=4; PB.sel.stage='meadow'")
    pg.keyboard.press("KeyW"); pg.keyboard.press("ArrowUp"); pg.evaluate("PB.step(60)"); pg.evaluate("PB.step(200)")
    pg.evaluate("for(let y=0;y<PB.board.ROWS;y++)for(let x=0;x<PB.board.COLS;x++)PB.paintCell(x,y,1+((x>>2)+(y>>2))%4,{force:true})")
    pg.evaluate("PB.step(30)")
    r = pg.evaluate("(()=>{const t0=performance.now(); for(let i=0;i<300;i++) PB.step(0); return (performance.now()-t0)/300})()")
    u = pg.evaluate("(()=>{const t0=performance.now(); PB.step(300); return (performance.now()-t0)/300})()")
    print("render only ms:", round(r,2), " update only ms:", round(u,2))
    b.close()
