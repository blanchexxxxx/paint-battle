"""Real frame rate of a running match (real requestAnimationFrame, not PB.step).

Every other test fast-forwards the game with PB.step(), which runs update() but renders at most once, so none of them
can see a slow render() (PR #2 painted the whole sea with a pattern every frame: about 100 fps -> about 15 fps, and
every test stayed green). This one opens a real Chrome window, starts a 4-player match on meadow, lake, stones and
corridor, lets the game's own requestAnimationFrame loop run, and measures 3 seconds: average fps and the worst frame.
It does that at 1000x860 with device pixel ratio 1 and 2 (DPR 2 = a high-dpi laptop: four times the pixels).

usage: python tests/fps_test.py [--url URL_OR_FILE] [--dpr1 50] [--dpr2 30] [--seconds 3] [--channel chrome] [--headless]
  --url     default: the local index.html; a file path or https URL tests another build (e.g. an old commit's index.html)
  --dpr1    fail if the average fps at DPR 1 is below this (default 50)
  --dpr2    fail if the average fps at DPR 2 is below this (default 30)
Exit code 1 if any stage is below its threshold.

Numbers depend on the machine and on what else it is doing. Another browser (or another test suite) running at the
same time pulls them down a lot; before calling a FAIL real, close other browsers and run it again. The window must
stay on screen: Chrome may still slow a window that is minimised, even with the flags below. A 60 Hz display caps the
result at 60 fps, so the default thresholds stay below that.
"""
import argparse, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent   # the repo
STAGES = ["meadow", "lake", "stones", "corridor"]

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--url", default=str(ROOT / "index.html"))
ap.add_argument("--dpr1", type=float, default=50)
ap.add_argument("--dpr2", type=float, default=30)
ap.add_argument("--seconds", type=float, default=3)
ap.add_argument("--channel", default="chrome")
ap.add_argument("--headless", action="store_true", help="headless Chrome may render on the CPU; numbers are not comparable")
a = ap.parse_args()
URL = a.url if "://" in a.url else pathlib.Path(a.url).resolve().as_uri()
LIMIT = {1: a.dpr1, 2: a.dpr2}

# counts frames with its own requestAnimationFrame callback; it runs in the same frames as the game's loop
MEASURE = """async (ms) => {
  const ts = [];
  await new Promise(done => { const t0 = performance.now();
    const f = t => { ts.push(t); if (t - t0 < ms) requestAnimationFrame(f); else done(); }; requestAnimationFrame(f); });
  const d = ts.slice(1).map((t, i) => t - ts[i]);
  return { frames: d.length, ms: ts[ts.length - 1] - ts[0], worst: Math.max(...d), hidden: document.hidden };
}"""

rows, bad = [], []
with sync_playwright() as p:
    b = p.chromium.launch(channel=a.channel, headless=a.headless, args=[
        "--disable-background-timer-throttling", "--disable-renderer-backgrounding",
        "--disable-backgrounding-occluded-windows", "--autoplay-policy=no-user-gesture-required"])
    for dpr in (1, 2):
        ctx = b.new_context(viewport={"width": 1000, "height": 860}, device_scale_factor=dpr)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for st in STAGES:
            pg.goto(URL); pg.wait_for_timeout(700)                # let the embedded images decode
            # a real mouse resting over the window would hover (and pick) another menu entry: park it, go to entry 0
            pg.mouse.move(1, 1); pg.wait_for_timeout(50)
            for _ in range(3):
                if pg.evaluate("PB.menuIdx") == 0: break
                pg.keyboard.press("ArrowDown")
            pg.keyboard.press("Space"); pg.wait_for_timeout(150)
            if pg.evaluate("PB.state") != "select": sys.exit(f"ERROR: Space did not open the select screen (state {pg.evaluate('PB.state')})")
            pg.evaluate(f"PB.sel.count = 4; PB.sel.stage = '{st}'")
            pg.keyboard.press("KeyW"); pg.keyboard.press("ArrowUp")
            # skip the 'ready' delay and the 3 s countdown in simulated time, then let the real loop run
            pg.evaluate("(() => { for (let i = 0; i < 900 && PB.state !== 'play'; i++) PB.step(1); })()")
            got = pg.evaluate("[PB.state, PB.board.stage, PB.players.length, document.getElementById('c').width, document.getElementById('c').height, devicePixelRatio]")
            if got[0] != "play" or got[1] != st or got[2] != 4 or got[5] != dpr:
                sys.exit(f"ERROR: expected a 4-player match on {st} at DPR {dpr}, got state/stage/players/dpr {got[0]}/{got[1]}/{got[2]}/{got[5]}")
            pg.wait_for_timeout(1000)                             # warm-up: layers built, CPUs moving
            m = pg.evaluate(MEASURE, a.seconds * 1000)
            if m["hidden"]: sys.exit("ERROR: the page was hidden while measuring (minimised window?); numbers would be wrong")
            if pg.evaluate("PB.state") != "play": sys.exit(f"ERROR: the match on {st} left the play state while measuring")
            fps = m["frames"] / m["ms"] * 1000
            ok = fps >= LIMIT[dpr]
            rows.append((dpr, st, got[3], got[4], fps, m["worst"], ok))
            if not ok: bad.append(f"{st} DPR {dpr}")
            print(f"{'PASS' if ok else 'FAIL'} DPR {dpr} {st:9s} canvas {got[3]}x{got[4]}  avg {fps:6.1f} fps  worst frame {m['worst']:6.1f} ms  (limit {LIMIT[dpr]:g} fps)", flush=True)
            if fps < 3 and m["worst"] > 900:
                print("     ^ about 1 frame per second: Chrome is throttling the window (covered, off screen or on another desktop?), not a slow render", flush=True)
        if errs: sys.exit("ERROR: page errors: " + " | ".join(errs[:3]))
        ctx.close()
    b.close()

print(f"{len(rows) - len(bad)}/{len(rows)} passed" + (f"; below the limit: {', '.join(bad)}" if bad else ""))
print("(other browsers or test suites running at the same time pull these numbers down; rerun before calling a FAIL real)")
sys.exit(1 if bad else 0)
