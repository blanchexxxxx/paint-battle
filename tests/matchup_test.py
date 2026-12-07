"""usage: python tests/matchup_test.py <screenshot_dir>   (takes about 10 minutes)

Character matchup test: every pair of the 8 characters (28 pairs) on several stages.
For each pair:
  1. skill-vs-skill interaction: B casts, then A casts on top of B's paint (and the reverse),
     with both players standing next to each other (overlapping shapes, locks, halves, slows, hops, dashes)
  2. a full 60 s CPU-vs-CPU match (both Hard), fast-forwarded, both characters using skills freely
After every step the board invariants are checked:
  - counts[] equals a recount of the half-cell array and sums to 2*PLAY
  - every locked cell is fully owned by its locker
  - every player is inside the board, not inside a hole, position finite
  - no JS exceptions
Also: four 4-player matches covering all 8 characters, and a stats table of who won each pair.
"""
import sys, itertools, pathlib, json
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent   # the repo

URL = (ROOT / "index.html").as_uri()
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(exist_ok=True)
CHARS = ["pig", "elephant", "rabbit", "chick", "penguin", "panda", "cat", "bear"]
STAGES = ["meadow", "lake", "stones", "corridor", "random"]

INV = r"""(() => {
  const b = PB.board, h = PB.half, c = PB.counts, bad = [];
  const re = new Array(10).fill(0);
  for (let i = 0; i < b.TOTAL * 2; i++) if (h[i] !== 255) re[h[i]]++;
  for (let k = 0; k < 10; k++) if (re[k] !== c[k]) bad.push(`count[${k}] ${c[k]} != recount ${re[k]}`);
  let s = 0; for (const v of c) s += v; if (s !== 2 * b.PLAY) bad.push(`sum ${s} != ${2 * b.PLAY}`);
  for (let i = 0; i < b.TOTAL; i++) { const o = PB.locked[i]; if (o && (h[2*i] !== o || h[2*i+1] !== o)) { bad.push(`locked cell ${i} owner ${o} has ${h[2*i]}/${h[2*i+1]}`); break; } }
  for (const p of PB.players) {
    if (!isFinite(p.x) || !isFinite(p.y)) bad.push(`P${p.id} NaN pos`);
    if (p.x < b.BX - 1 || p.x > b.BX + b.BW + 1 || p.y < b.BY - 1 || p.y > b.BY + b.BH + 1) bad.push(`P${p.id} outside board`);
    const cx = Math.floor((p.x - b.BX) / b.CELL), cy = Math.floor((p.y - b.BY) / b.CELL);
    if (!p.hop && h[2 * (cy * b.COLS + cx)] === 255) bad.push(`P${p.id} inside hole`);
  }
  return bad;
})()"""

AI = "{lv:2, plan:[], think:0, stuckT:0, lx:0, ly:0, dir:0, phase:1.3, pauseT:0, wpT:0}"

res = {"checks": 0, "fail": []}
def check(name, ok, info=""):
    res["checks"] += 1
    if not ok:
        res["fail"].append(f"{name} {info}"); print("FAIL", name, info)

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    pg = b.new_context(viewport={"width": 1100, "height": 800}, locale="zh-CN").new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(500)
    ev = pg.evaluate

    def start(chars, stage, count=2):
        ev("PB.settings.lang='zh'")
        if ev("PB.state") != "menu":
            pg.keyboard.press("Escape")
        pg.keyboard.press("Space"); pg.wait_for_timeout(50)          # 2 Players select
        ev(f"""(()=>{{ const s=PB.sel; s.count={count}; s.stage='{stage}';
               {json.dumps(chars)}.forEach((c,i)=>{{ s.slots[i].ch=c; s.slots[i].ready=false; }}); }})()""")
        pg.keyboard.press("KeyW"); pg.keyboard.press("ArrowUp")
        ev("PB.step(60)")                                            # 'ready' delay → countdown
        ev("PB.step(200)")                                           # countdown → play
        assert ev("PB.state") == "play", ev("PB.state")

    win = {}
    for idx, (a, bch, rnd_) in enumerate((a, b_, r) for r in (0, 1) for (a, b_) in itertools.combinations(CHARS, 2)):
        stage = STAGES[(idx + rnd_ * 2) % len(STAGES)]
        tag = f"{a} vs {bch} @{stage}"
        start([a, bch], stage)
        chars_in = ev("PB.players.map(p=>p.ch).join()")
        check(f"{tag}: characters", chars_in == f"{a},{bch}", chars_in)
        # --- 1. skill-on-skill interaction, standing next to each other in open floor
        for first, second in ((1, 0), (0, 1)):
            ev(f"""(()=>{{ const b=PB.board, P=PB.players;
                // find an open spot (no holes within 4 cells) near the centre
                let best=null;
                for (let r=0;r<20 && !best;r++) for (let dy=-r;dy<=r && !best;dy++) for (let dx=-r;dx<=r && !best;dx++) {{
                  const x=Math.floor(b.COLS/2)+dx, y=Math.floor(b.ROWS/2)+dy; let ok=true;
                  for (let yy=-4;yy<=4&&ok;yy++) for (let xx=-5;xx<=5&&ok;xx++) {{ const X=x+xx,Y=y+yy; if (X<0||Y<0||X>=b.COLS||Y>=b.ROWS||PB.half[2*(Y*b.COLS+X)]===255) ok=false; }}
                  if (ok) best=[x,y];
                }}
                const [x,y]=best||[Math.floor(b.COLS/2),Math.floor(b.ROWS/2)];
                P[0].x=b.BX+(x-1+.5)*b.CELL; P[0].y=b.BY+(y+.5)*b.CELL; P[0].mdx=1; P[0].mdy=0;
                P[1].x=b.BX+(x+1+.5)*b.CELL; P[1].y=b.BY+(y+.5)*b.CELL; P[1].mdx=-1; P[1].mdy=0;
                for (const q of P) {{ q.cd=0; q.frozenT=0; q.kx=q.ky=0; q.hop=null; q.dashT=0; q.ai = q.ai || {AI}; }}
                PB.useSkill(P[{first}]); }})()""")
            ev("PB.step(30)")
            ev(f"PB.players[{second}].cd=0; PB.useSkill(PB.players[{second}])")
            ev("PB.step(110)")                                       # eggs hatch, hops land, dashes end
            bad = ev(INV); check(f"{tag}: skill interaction (P{first+1} first)", not bad, bad)
            owned = ev("[PB.counts[1], PB.counts[2]]")
            check(f"{tag}: both skills painted", owned[0] > 6 and owned[1] > 6, owned)
        # --- 2. full CPU-vs-CPU match, fast-forwarded
        ev(f"PB.players[0].ai = {AI}; PB.players[1].ai = {AI}; PB.timeLeft = 60")
        for k in range(12):
            ev("PB.step(300)")                                       # 5 s of game time per chunk
            bad = ev(INV)
            if bad: check(f"{tag}: match t={5*(k+1)}s", False, bad); break
            if ev("PB.state") == "over": break
        else:
            check(f"{tag}: match invariants", True)
        ev("PB.step(30)")
        check(f"{tag}: match ended", ev("PB.state") == "over", ev("PB.state"))
        r = ev("PB.ranking()"); pc = ev("PB.players.map(p=>+(p.id && (PB.counts[p.id]/(2*PB.board.PLAY)*100)).toFixed(1))")
        win[(a, bch, rnd_)] = (r[0], pc)
        print(f"{tag:34s} winner={[a, bch][r[0]-1]:8s} {pc}")
        if idx % 7 == 0: pg.screenshot(path=str(OUT / f"pair_{a}_{bch}.png"))
    # --- rabbit hops toward holes from random spots next to holes
    for stage in ("lake", "stones", "corridor"):
        start(["rabbit", "pig"], stage)
        bad_all = []
        for k in range(60):
            ev("""(()=>{ const b=PB.board, P=PB.players[0];
                // random floor cell that has a hole within 3 cells
                for (let t=0;t<500;t++){ const x=Math.floor(Math.random()*b.COLS), y=Math.floor(Math.random()*b.ROWS);
                  if (PB.half[2*(y*b.COLS+x)]===255) continue; let near=false;
                  for (let d=-3;d<=3&&!near;d++) for (let e=-3;e<=3&&!near;e++){ const X=x+d,Y=y+e; if(X>=0&&Y>=0&&X<b.COLS&&Y<b.ROWS&&PB.half[2*(Y*b.COLS+X)]===255) near=true; }
                  if (near){ P.x=b.BX+(x+.5)*b.CELL; P.y=b.BY+(y+.5)*b.CELL; break; } }
                const a=Math.floor(Math.random()*8)*Math.PI/4; P.mdx=Math.round(Math.cos(a)); P.mdy=Math.round(Math.sin(a));
                P.cd=0; P.frozenT=0; P.hop=null; PB.useSkill(P); })()""")
            ev("PB.step(40)")
            bad = ev(INV)
            if bad: bad_all.append(bad)
        check(f"rabbit hop never lands in a hole @{stage} (60 hops)", not bad_all, bad_all[:2])
        print(f"rabbit hop @{stage}: {60 - len(bad_all)}/60 ok")
    # --- 4-player matches covering all 8 characters
    for grp, stage in (([0, 1, 2, 3], "meadow"), ([4, 5, 6, 7], "cross"), ([0, 2, 4, 6], "lake"), ([1, 3, 5, 7], "random")):
        chars = [CHARS[i] for i in grp]
        start(chars, stage, 4)
        ev(f"PB.players[0].ai = {AI}; PB.players[1].ai = {AI}; PB.players.forEach(p=>p.ai.lv=2)")
        bad = []
        for k in range(12):
            ev("PB.step(300)"); bad = ev(INV)
            if bad or ev("PB.state") == "over": break
        check(f"4P {chars} @{stage}", not bad and ev("PB.state") in ("over", "play"), bad)
        ev("PB.step(30)")
        pg.screenshot(path=str(OUT / f"4p_{stage}.png"))
        pc = ev("PB.players.map(p=>+(PB.counts[p.id]/(2*PB.board.PLAY)*100).toFixed(1))")
        print(f"4P {chars} @{stage}: {pc}")
    check("no JS errors", not errs, errs[:5])
    b.close()

# win table
wins = {c: 0 for c in CHARS}
for (a, bch, _r), (w, _) in win.items(): wins[[a, bch][w - 1]] += 1
print("\nwins per character (out of 7 pairings):", wins)
print(f"\n{res['checks'] - len(res['fail'])}/{res['checks']} checks passed")
