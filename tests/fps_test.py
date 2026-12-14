"""Real frame rate of a running match (real requestAnimationFrame, not PB.step).

Every other test fast-forwards the game with PB.step(), which runs update() but renders at most once, so none of them
can see a slow render() (PR #2 painted the whole sea with a pattern every frame: about 100 fps -> about 15 fps, and
every test stayed green). This one opens a real Chrome window, starts a 4-player match on meadow, lake, stones and
corridor, lets the game's own requestAnimationFrame loop run, and measures average fps and the worst frame.
It does that at 1000x860 with device pixel ratio 1 and 2 (DPR 2 = a high-dpi laptop: four times the pixels).

usage: python tests/fps_test.py [--url URL_OR_FILE] [--dpr1 50] [--dpr2 30] [--runs 3] [--seconds 3] [--warmup 1]
                                [--channel chrome] [--headless]
  --url     default: the local index.html; a file path or https URL tests another build (e.g. an old commit's index.html)
  --dpr1    fail if the median fps at DPR 1 is below this (default 50)
  --dpr2    fail if the median fps at DPR 2 is below this (default 30)
  --runs    measurements per stage and DPR, each in a freshly loaded match (default 3); the MEDIAN is judged
  --seconds length of one measurement (default 3)
  --warmup  frames of the first N seconds of play are thrown away before measuring (default 1)
Exit code 1 if any stage is below its threshold.

Noise and how it is handled (the same build used to swing between 3/8 and 8/8 from one run to the next):
  - every stage / DPR is measured --runs times in a fresh page and judged on the median, so one stalled run
    (a 300-1000 ms hitch, another program grabbing the CPU) does not decide the result; every run is printed;
  - a result that looks like Chrome throttling the window (median below 5 fps, a worst frame of about 1 s, or the
    page not visible while measuring) is measured again, up to 2 more times, and the output says so (RETRY / THROTTLED);
  - document.visibilityState and document.hasFocus() are sampled on every measured frame; a hidden page or a window
    without focus is printed next to the run (`hidden N/M frames`, `no focus`).
  - the power state is printed first (Windows only). On battery, and above all on a low battery with Energy Saver on,
    Windows clocks the CPU and GPU down: on 2026-12-14 the fixed build dropped from about 100 fps to 20-30 fps on every
    stage at 11% battery (CPU at 53% of its top frequency) and came back once plugged in. Results taken on battery
    are marked and are not comparable with results taken on mains power.
A real regression is far below the threshold on every run (the static-sea fix took this from 6-13 fps to about
100 fps), so the median of 3 separates it cleanly from noise. Other browsers or test suites running at the same time
still pull all numbers down; the window must stay on screen. A 60 Hz display caps the result at 60 fps, so the
default thresholds stay below that.
"""
import argparse, pathlib, statistics, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent   # the repo
STAGES = ["meadow", "lake", "stones", "corridor"]
RETRIES = 2                 # extra attempts for a result that looks throttled
THROTTLE_FPS = 5            # median below this: throttled window, not a slow render
THROTTLE_FRAME_MS = 900     # a worst frame of about 1 s: Chrome's 1-frame-per-second throttling

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--url", default=str(ROOT / "index.html"))
ap.add_argument("--dpr1", type=float, default=50)
ap.add_argument("--dpr2", type=float, default=30)
ap.add_argument("--runs", type=int, default=3)
ap.add_argument("--seconds", type=float, default=3)
ap.add_argument("--warmup", type=float, default=1)
ap.add_argument("--channel", default="chrome")
ap.add_argument("--headless", action="store_true", help="headless Chrome may render on the CPU; numbers are not comparable")
a = ap.parse_args()
if a.runs < 1: sys.exit("ERROR: --runs must be at least 1")
URL = a.url if "://" in a.url else pathlib.Path(a.url).resolve().as_uri()
LIMIT = {1: a.dpr1, 2: a.dpr2}

# Counts frames with its own requestAnimationFrame callback (it runs in the same frames as the game's loop).
# Frames of the first `warm` ms are thrown away; then `ms` are measured. Visibility and focus are sampled every frame.
MEASURE = """async ([warm, ms]) => {
  const ts = []; let hidden = 0, unfocused = 0;
  await new Promise(done => { const t0 = performance.now(); let m0 = -1;
    const f = t => {
      if (m0 < 0 && t - t0 >= warm) m0 = t;
      if (m0 >= 0) { ts.push(t); if (document.visibilityState !== 'visible') hidden++; if (!document.hasFocus()) unfocused++; }
      if (m0 < 0 || t - m0 < ms) requestAnimationFrame(f); else done(); };
    requestAnimationFrame(f); });
  const d = ts.slice(1).map((t, i) => t - ts[i]);
  return { frames: d.length, ms: ts[ts.length - 1] - ts[0], worst: Math.max(...d), samples: ts.length, hidden, unfocused };
}"""


def start_match(pg, st, dpr):
    # a throttled or overloaded window sometimes drops the menu key presses: reload and try again before giving up
    for tries in range(3):
        got = try_start(pg, st)
        if got[0] == "play" and got[1] == st and got[2] == 4 and got[5] == dpr: return got[3], got[4]
        print(f"     (match on {st} did not start, state/stage/players/dpr {got[0]}/{got[1]}/{got[2]}/{got[5]}: reloading)", flush=True)
    sys.exit(f"ERROR: expected a 4-player match on {st} at DPR {dpr}, got state/stage/players/dpr {got[0]}/{got[1]}/{got[2]}/{got[5]}")


def try_start(pg, st):
    pg.goto(URL); pg.wait_for_timeout(700)                # let the embedded images decode
    pg.bring_to_front()
    # a real mouse resting over the window would hover (and pick) another menu entry: park it, go to entry 0
    pg.mouse.move(1, 1); pg.wait_for_timeout(50)
    for _ in range(3):
        if pg.evaluate("PB.menuIdx") == 0: break
        pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Space"); pg.wait_for_timeout(150)
    if pg.evaluate("PB.state") == "select":
        pg.evaluate(f"PB.sel.count = 4; PB.sel.stage = '{st}'")
        pg.keyboard.press("KeyW"); pg.keyboard.press("ArrowUp")
        # skip the 'ready' delay and the 3 s countdown in simulated time, then let the real loop run
        pg.evaluate("(() => { for (let i = 0; i < 900 && PB.state !== 'play'; i++) PB.step(1); })()")
    return pg.evaluate("[PB.state, PB.board.stage, PB.players.length, document.getElementById('c').width, document.getElementById('c').height, devicePixelRatio]")


def measure_once(pg, st, dpr):
    cw, chh = start_match(pg, st, dpr)
    m = pg.evaluate(MEASURE, [a.warmup * 1000, a.seconds * 1000])
    if pg.evaluate("PB.state") != "play": sys.exit(f"ERROR: the match on {st} left the play state while measuring")
    m["fps"] = m["frames"] / m["ms"] * 1000 if m["ms"] > 0 else 0.0
    return cw, chh, m


def flags(m):
    f = []
    if m["hidden"]: f.append(f"hidden {m['hidden']}/{m['samples']} frames")
    if m["unfocused"]: f.append("no focus" if m["unfocused"] == m["samples"] else f"no focus {m['unfocused']}/{m['samples']} frames")
    return f


def throttled(ms):
    med = statistics.median(m["fps"] for m in ms)
    return med < THROTTLE_FPS or any(m["worst"] >= THROTTLE_FRAME_MS or m["hidden"] for m in ms)


def power_state():
    """'mains', or a warning like 'on battery 11%, Energy Saver on'; None where it can't be read (not Windows)."""
    try:
        import ctypes
        class SPS(ctypes.Structure):
            _fields_ = [("ac", ctypes.c_ubyte), ("flag", ctypes.c_ubyte), ("pct", ctypes.c_ubyte), ("saver", ctypes.c_ubyte),
                        ("life", ctypes.c_ulong), ("full", ctypes.c_ulong)]
        s = SPS()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s)): return None
    except Exception:
        return None
    if s.ac == 1: return "mains"
    return "on battery" + (f" {s.pct}%" if s.pct <= 100 else "") + (", Energy Saver on" if s.saver else "")


POWER = power_state()
if POWER and POWER != "mains":
    print(f"WARNING: {POWER}. Windows slows the CPU and GPU down on battery; plug in before trusting these numbers "
          "(a low battery took the fixed build from about 100 fps to 20-30 fps).", flush=True)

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
            for attempt in range(RETRIES + 1):
                ms = []
                for _ in range(a.runs):
                    cw, chh, m = measure_once(pg, st, dpr)
                    ms.append(m)
                thr = throttled(ms)
                if not thr or attempt == RETRIES: break
                med = statistics.median(m["fps"] for m in ms)
                print(f"RETRY DPR {dpr} {st:9s} looks throttled (median {med:.1f} fps, worst frame {max(m['worst'] for m in ms):.0f} ms, "
                      f"hidden {sum(m['hidden'] for m in ms)} frames): measuring again ({attempt + 1}/{RETRIES})", flush=True)
            fps = statistics.median(m["fps"] for m in ms)
            worst = max(m["worst"] for m in ms)
            ok = fps >= LIMIT[dpr]
            note = sorted({x for m in ms for x in flags(m)})
            if thr: note.insert(0, f"THROTTLED after {RETRIES} retries: about 1 frame per second, Chrome is slowing the window (covered, off screen, minimised?), not a slow render")
            elif attempt: note.insert(0, f"after {attempt} retr{'y' if attempt == 1 else 'ies'}")
            rows.append((dpr, st, cw, chh, fps, worst, ok, [m["fps"] for m in ms]))
            if not ok: bad.append(f"{st} DPR {dpr}")
            runs = ", ".join(f"{m['fps']:.1f}" for m in ms)
            print(f"{'PASS' if ok else 'FAIL'} DPR {dpr} {st:9s} canvas {cw}x{chh}  median {fps:6.1f} fps  runs [{runs}]  "
                  f"worst frame {worst:6.1f} ms  (limit {LIMIT[dpr]:g} fps)" + (f"  [{'; '.join(note)}]" if note else ""), flush=True)
        if errs: sys.exit("ERROR: page errors: " + " | ".join(errs[:3]))
        ctx.close()
    b.close()

print(f"{len(rows) - len(bad)}/{len(rows)} passed (median of {a.runs} run{'s' if a.runs > 1 else ''} each)"
      + (f"; below the limit: {', '.join(bad)}" if bad else ""))
print("summary: " + "  ".join(f"D{d}/{st} {f:.1f}" for d, st, _, _, f, _, _, _ in rows))
if POWER and POWER != "mains" or power_state() not in (None, "mains"):
    print(f"WARNING: measured {POWER} (now: {power_state()}): not comparable with results on mains power")
print("(other browsers or test suites running at the same time pull these numbers down; rerun before calling a FAIL real)")
sys.exit(1 if bad else 0)
