"""Whiteboard requirements test: one section per item on zemi's whiteboard (items, grey ink, 3rd/4th CPU,
speed items, random field size, stages, bonus lines, locked cells, character skills, two-coat cells,
half cells) plus a global invariant (counts == half-cells on the board) checked after every section and
on every frame of two all-CPU soak matches.
usage: python tests/whiteboard_test.py <screenshot_dir> [url or -] [chrome|msedge]
(url "-" = the local index.html; pass the GitHub Pages URL to test the live site)

The real requestAnimationFrame loop is stopped right after the page loads, so the game only advances
through PB.step(): ink splats and item spawns happen at known game times and nothing moves between two
evaluate() calls. That keeps every check deterministic.
Checks tagged with a known bug id print KNOWN-FAIL (counted separately) instead of FAIL while the bug is open;
if such a check starts passing it prints PASS with a note, so the tag can be removed."""
import sys, json, pathlib
from playwright.sync_api import sync_playwright

try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception: pass

ROOT = pathlib.Path(__file__).resolve().parent.parent   # the repo
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "out"); OUT.mkdir(exist_ok=True)
URL = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "-" else (ROOT / "index.html").as_uri()
CH = sys.argv[3] if len(sys.argv) > 3 else "chrome"
res, known = [], []
def check(name, ok, info="", bug=None):
    ok = bool(ok)
    if bug and not ok:
        known.append(name); print("KNOWN-FAIL " + name, info, f"[{bug}]"); return
    res.append(ok)
    print(("PASS " if ok else "FAIL ") + name, info, f"[{bug} no longer reproduces]" if bug else "")

# Helpers that live in the page (window.WB; the game already has a global T = text table). Cells are (x, y) board coordinates; ids 1..4 = players, 9 = ink, 0 = empty.
HELPERS = r"""
window.WB = {
  b: () => PB.board,
  idx: (x, y) => y * PB.board.COLS + x,
  // wipe a rectangle back to plain empty floor (paintCell with owner 0 keeps counts[] in sync)
  clear(x0, y0, x1, y1) { const b = PB.board;
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
      if (x < 0 || y < 0 || x >= b.COLS || y >= b.ROWS) continue;
      const i = y * b.COLS + x; if (PB.half[2 * i] === 255) continue;
      PB.hard[i] = 0; PB.lockTile[i] = 0; PB.locked[i] = 0; PB.paintCell(x, y, 0, { force: true });
    }
    for (let k = PB.lines.length - 1; k >= 0; k--)
      if (PB.lines[k].cells.some(i => { const x = i % b.COLS, y = (i / b.COLS) | 0; return x >= x0 - 1 && x <= x1 + 1 && y >= y0 - 1 && y <= y1 + 1; }))
        PB.lines.splice(k, 1);
  },
  place(pi, cx, cy) { const b = PB.board, p = PB.players[pi];
    p.x = b.BX + (cx + .5) * b.CELL; p.y = b.BY + (cy + .5) * b.CELL; p.ox = p.x; p.oy = p.y;
    p.kx = p.ky = 0; p.dashT = 0; p.slideT = 0; p.hop = null; p.speedT = 0; p.slowT = 0; p.brushT = 0; p.frozenT = 0;
    p.lastCell = cy * b.COLS + cx; },
  park(pi, cx, cy) { WB.place(pi, cx, cy); PB.players[pi].frozenT = 1e9; },
  // park P1 and P2 in two corners that are not on or next to a bonus line
  parkAway() { const b = PB.board, near = (x, y) => PB.lines.some(l => l.cells.some(i => Math.abs(i % b.COLS - x) <= 2 && Math.abs(((i / b.COLS) | 0) - y) <= 2));
    const c = [[1, 1], [b.COLS - 2, b.ROWS - 2], [b.COLS - 2, 1], [1, b.ROWS - 2]].filter(([x, y]) => !near(x, y));
    WB.park(0, ...c[0]); WB.park(1, ...c[1]); },
  cell: p => { const b = PB.board; return [Math.floor((p.x - b.BX) / b.CELL), Math.floor((p.y - b.BY) / b.CELL)]; },
  // full cells owned by id inside a rectangle, as [x, y]
  owned(x0, y0, x1, y1, id) { const r = []; for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) if (PB.full(WB.idx(x, y)) === id) r.push([x, y]); return r; },
  // half-only cells inside a rectangle: [x, y, which] where only half `which` belongs to id
  halfs(x0, y0, x1, y1, id) { const r = []; for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
      const i = WB.idx(x, y), a = PB.half[2 * i], c = PB.half[2 * i + 1];
      if (a === id && c !== id) r.push([x, y, 0]); if (c === id && a !== id) r.push([x, y, 1]); } return r; },
  snap() { WB.s = Array.from(PB.half); },
  // half-cells that turned into id since snap()
  diff(id) { const r = []; for (let k = 0; k < WB.s.length; k++) if (PB.half[k] === id && WB.s[k] !== id) r.push(k); return r; },
  move(pi, frames) { const p = PB.players[pi], x0 = p.x, y0 = p.y; PB.step(frames);
    return [(p.x - x0) / PB.board.CELL, (p.y - y0) / PB.board.CELL]; },
  lockTo(x, y, id) { const i = WB.idx(x, y); PB.hard[i] = 0; PB.lockTile[i] = 1; PB.paintCell(x, y, id); return PB.locked[i]; },
  // global invariant: counts[] == what is really on the board, and it adds up to every half-cell
  inv() { const b = PB.board, h = PB.half, c = PB.counts, real = new Array(10).fill(0);
    let voids = 0, bad = 0, pair = 0, lockBad = 0, sum = 0;
    for (let k = 0; k < 2 * b.TOTAL; k++) { const v = h[k]; if (v === 255) voids++; else if (v <= 4 || v === 9) real[v]++; else bad++; }
    for (let i = 0; i < b.TOTAL; i++) { if ((h[2 * i] === 255) !== (h[2 * i + 1] === 255)) pair++;
      if (PB.locked[i] && PB.full(i) !== PB.locked[i]) lockBad++; }
    for (const v of c) sum += v;
    const same = real.every((v, i) => v === c[i]);
    return { ok: sum === 2 * b.PLAY && same && !bad && !pair && voids === 2 * (b.TOTAL - b.PLAY) && !lockBad,
             sum, halves: 2 * b.PLAY, counts: c.slice(), real, bad, pair, lockBad }; },
  // canvas pixel at a logical coordinate
  px(lx, ly) { const cv = document.getElementById('c'), k = cv.width / PB.W;
    const d = cv.getContext('2d').getImageData(Math.round(lx * k), Math.round(ly * k), 1, 1).data; return [d[0], d[1], d[2]]; },
  connected() { const b = PB.board, h = PB.half, seen = new Uint8Array(b.TOTAL); let start = -1, n = 0;
    for (let i = 0; i < b.TOTAL; i++) if (h[2 * i] !== 255) { start = i; break; }
    if (start < 0) return false; const st = [start]; seen[start] = 1;
    while (st.length) { const i = st.pop(), x = i % b.COLS; n++;
      for (const j of [x > 0 ? i - 1 : -1, x < b.COLS - 1 ? i + 1 : -1, i - b.COLS, i + b.COLS])
        if (j >= 0 && j < b.TOTAL && !seen[j] && h[2 * j] !== 255) { seen[j] = 1; st.push(j); } }
    return n === b.PLAY; },
};
"""

CHARS = ["pig", "elephant", "rabbit", "chick", "penguin", "panda", "cat", "bear"]
PAINT = {"pig": (0xf3, 0xb3, 0xc3), "elephant": (0xa9, 0xcb, 0xe9)}

with sync_playwright() as p:
    b = p.chromium.launch(channel=CH, args=["--autoplay-policy=no-user-gesture-required"])
    pg = b.new_context(viewport={"width": 1280, "height": 800}, locale="zh-CN").new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
    pg.goto(URL); pg.wait_for_timeout(600)
    ev = pg.evaluate; kb = pg.keyboard
    ev("window.requestAnimationFrame = () => 0"); pg.wait_for_timeout(150)   # stop the real-time loop
    ev(HELPERS)
    W, H = ev("PB.W"), ev("PB.H")

    def click(x, y):
        r = ev("(()=>{const r=document.getElementById('c').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
        pg.mouse.click(r[0] + x / W * r[2], r[1] + y / H * r[3])
    def ui(name):
        ev("PB.step(0)")                                     # render, so the hit regions are current
        q = ev(f"PB.ui('{name}')"); assert q, name; click(*q)
    def to_menu():
        for _ in range(3):
            if ev("PB.state") == "menu": return
            kb.press("Escape")
        assert ev("PB.state") == "menu", ev("PB.state")
    def fresh(stage="meadow", count=2, mode="pvp", chars=("pig", "elephant", "rabbit", "chick"), extra=0):
        """menu -> select -> ready -> countdown -> play, all on game time. Ink comes 3 s and items 8 s into play."""
        to_menu()
        target = 0 if mode == "pvp" else 1
        while ev("PB.menuIdx") != target: kb.press("ArrowDown")
        kb.press("Space")
        assert ev("PB.state") == "select" and ev("PB.mode") == mode
        ui(f"count:{count}"); ui(f"stage:{stage}")
        ev(f"(cs=>cs.forEach((c,i)=>PB.sel.slots[i].ch=c))({json.dumps(list(chars)[:count])})")
        kb.press("KeyW")
        if mode == "pvp": kb.press("ArrowUp")
        # 0.9 s "go" delay on the select screen, then the 3 s countdown; stop on the exact frame play starts
        st = ev("(()=>{let n=0; while(PB.state==='select'&&n<120){PB.step(1);n++} while(PB.state==='count'&&n<400){PB.step(1);n++} return PB.state})()")
        assert st == "play", st
        if extra: ev(f"PB.step({extra})")
    def inv(tag):
        r = ev("WB.inv()")
        check(f"[不变量] {tag}: counts 之和 = 半格总数，且与 half 实际统计一致", r["ok"],
              "" if r["ok"] else json.dumps(r))
    def held(key, js):
        kb.down(key)
        try: return ev(js)
        finally: kb.up(key)
    def shot(n): ev("PB.step(0)"); pg.screenshot(path=str(OUT / f"wb_{n}.png"))

    # =============================================================== R5 random field size
    sizes = []
    for k in range(8):
        fresh("random")
        bd = ev("PB.board")
        sizes.append((bd["COLS"], bd["ROWS"]))
        lo, hi = max(16, min(34, round(bd["COLS"] * .55))), max(16, min(34, round(bd["COLS"] * .8)))
        ok = (bd["stage"] == "wild" and 24 <= bd["COLS"] <= 46 and lo <= bd["ROWS"] <= hi and bd["CELL"] >= 17
              and bd["BX"] >= 16 and bd["BY"] >= 84 and bd["BX"] + bd["BW"] <= 816 and bd["BY"] + bd["BH"] <= 684
              and bd["BW"] == bd["COLS"] * bd["CELL"] and bd["BH"] == bd["ROWS"] * bd["CELL"])
        check(f"[R5 随机尺寸] 第{k + 1}局 尺寸在范围内且棋盘装进画面", ok,
              f'{bd["COLS"]}x{bd["ROWS"]} cell={bd["CELL"]} at ({bd["BX"]},{bd["BY"]}) {bd["BW"]}x{bd["BH"]}')
        sp = ev("PB.players.every(p=>{const [x,y]=WB.cell(p);return PB.half[2*WB.idx(x,y)]!==255})")
        check(f"[R5 随机尺寸] 第{k + 1}局 出生点在地面上、场地连通", sp and ev("WB.connected()"))
    check("[R5 随机尺寸] 8 局里至少 4 种不同尺寸", len(set(sizes)) >= 4, sizes)
    inv("随机关卡")
    fixed = set()
    for k in range(3):
        fresh("meadow"); bd = ev("PB.board"); fixed.add((bd["COLS"], bd["ROWS"]))
    check("[R5 随机尺寸] 固定关卡（草地）每局尺寸不变 40x30", fixed == {(40, 30)}, fixed)

    # =============================================================== R6 stages
    DIMS = {"meadow": (40, 30), "lake": (40, 30), "cross": (36, 30), "stones": (44, 32), "mini": (26, 19), "corridor": (48, 22)}
    names = set()
    for st in ["random", "meadow", "lake", "cross", "stones", "mini", "corridor"]:
        fresh(st, count=4)
        bd = ev("PB.board"); names.add(bd["stage"])
        if st in DIMS:
            check(f"[R6 关卡] {st} 尺寸 {DIMS[st][0]}x{DIMS[st][1]}", (bd["COLS"], bd["ROWS"]) == DIMS[st], f'{bd["COLS"]}x{bd["ROWS"]}')
        ok = bd["PLAY"] > 300 and ev("WB.connected()")
        check(f"[R6 关卡] {st} 可玩面积 >300 且所有地面连通", ok, f'play={bd["PLAY"]}')
        sp = ev("(()=>{const c=PB.players.map(p=>WB.cell(p));return c.every(([x,y])=>PB.half[2*WB.idx(x,y)]!==255) && new Set(c.map(String)).size===c.length})()")
        check(f"[R6 关卡] {st} 4 人出生点都在地面且互不重合", sp)
        hard_ok = ev("""(()=>{const b=PB.board,h=PB.hard;let n=0,bad=0;
            for(let y=0;y<b.ROWS;y++)for(let x=0;x<b.COLS;x++){const i=y*b.COLS+x;if(!h[i])continue;n++;
              if(PB.half[2*i]===255||PB.lockTile[i])bad++;
              const x0=x&~1,y0=y&~1;for(const [dx,dy] of [[0,0],[1,0],[0,1],[1,1]])if(!h[(y0+dy)*b.COLS+x0+dx])bad++;}
            return [n,bad]})()""")
        lk = ev("PB.lockTile.reduce((a,v)=>a+v,0)")
        check(f"[R6 关卡] {st} 有木地板(整块 2x2、不在锁定格上)、锁定格、奖励线",
              hard_ok[0] > 0 and hard_ok[1] == 0 and lk > 0 and len(ev("PB.lines")) >= 1, f"hard={hard_ok} lock={lk} lines={len(ev('PB.lines'))}")
        inv(f"关卡 {st} 开局")
    check("[R6 关卡] 7 个关卡生成 7 种不同地图", len(names) == 7, sorted(names))
    to_menu(); kb.press("Space")
    st0 = ev("PB.sel.stage"); seen = []
    for _ in range(7): kb.press("KeyR"); seen.append(ev("PB.sel.stage"))
    check("[R6 关卡] 选关界面 R 键轮换 7 个关卡后回到起点", len(set(seen)) == 7 and seen[-1] == st0, seen)

    # =============================================================== R3 3rd / 4th CPU
    for mode, n, want in [("pvp", 3, [False, False, True]), ("pvp", 4, [False, False, True, True]),
                          ("pve", 2, [False, True]), ("pve", 3, [False, True, True]), ("pve", 4, [False, True, True, True])]:
        fresh("meadow", count=n, mode=mode, chars=CHARS[:4])
        ai = ev("PB.players.map(p=>!!p.ai)")
        check(f"[R3 电脑] {mode} {n} 人: 3、4 号位是电脑", ai == want, ai)
    cols = ev("PB.players.map(p=>p.c.key)")
    check("[R3 电脑] 4 人局每人颜色不同", len(set(cols)) == 4, cols)
    walk = ev("""(()=>{ const c0=PB.players.map(p=>PB.counts[p.id]), d=PB.players.map(()=>0);
        for(let f=0;f<600;f++){ const q=PB.players.map(p=>[p.x,p.y]); PB.step(1); PB.players.forEach((p,i)=>d[i]+=Math.hypot(p.x-q[i][0],p.y-q[i][1])); }
        return PB.players.map((p,i)=>[d[i]/PB.board.CELL, c0[i], PB.counts[p.id]]); })()""")   # 10 s, P1 stands still
    for s in (1, 2, 3):
        check(f"[R3 电脑] CPU{s + 1} 10 秒内自己走动并涂色", walk[s][0] > 10 and walk[s][2] > walk[s][1] + 20,
              f"walked {walk[s][0]:.1f} cells, {walk[s][1]}->{walk[s][2]} halves")
    # freeze item picked by P1 stops all three CPUs, and they resume afterwards
    # (a CPU may have picked up a freeze/slow item during the walk: start from a clean state)
    ev("PB.items.length=0; PB.players.forEach(p=>{p.frozenT=0;p.slowT=0}); (()=>{const [x,y]=WB.cell(PB.players[0]); PB.spawnItem('freeze',x,y);})(); PB.step(1)")
    fz = ev("PB.players.map(p=>p.frozenT)")
    pos0 = ev("PB.players.slice(1).map(p=>[p.x,p.y])"); ev("PB.step(60)"); pos1 = ev("PB.players.slice(1).map(p=>[p.x,p.y])")
    check("[R3 电脑] 冰冻道具让 3 个 CPU 都停 2 秒，自己不受影响", fz[0] == 0 and all(f > 1.9 for f in fz[1:]) and pos0 == pos1, fz)
    ev("PB.step(120)"); pos2 = ev("PB.players.slice(1).map(p=>[p.x,p.y])")
    check("[R3 电脑] 冰冻结束后 CPU 恢复走动", sum(a != b for a, b in zip(pos1, pos2)) >= 2)
    inv("4 人 CPU 局")

    # =============================================================== R4 speed items (+ R1 speed/slow pick-up)
    fresh("meadow")
    ev("WB.clear(0,0,39,29)")
    def run(pi, key, cx, cy, frames=30, setup=""):
        ev(f"WB.place({pi},{cx},{cy}); {setup}")
        return held(key, f"WB.move({pi},{frames})")[0]
    ev("WB.park(1,36,27)")
    base = run(0, "KeyD", 3, 3)
    check("[R4 速度] 基础速度 30 帧约 3.75 格 (150px/s)", abs(base - 3.75) < .05, f"{base:.3f}")
    ev("WB.place(0,3,6); PB.items.length=0; PB.spawnItem('speed',3,6); PB.step(1)")
    st = ev("[PB.players[0].speedT, PB.items.length]")
    fast = held("KeyD", "WB.move(0,30)")[0]
    check("[R4 速度] 加速道具: 被拾取并消失，speedT≈3", st[0] > 2.9 and st[1] == 0, st)
    check("[R4 速度] 加速道具: 位移 = 1.7 倍", abs(fast / base - 1.7) < .03, f"{fast / base:.3f}")
    ev("PB.step(182)")                                       # > 3 s later
    st = ev("PB.players[0].speedT")
    after = held("KeyD", "WB.move(0,30)")[0]
    check("[R4 速度] 加速 3 秒后失效，速度回到基础值", st == 0 and abs(after / base - 1) < .03, f"{after / base:.3f}")
    # slow: picked by P1 -> P2 slowed, P1 not
    ev("WB.place(1,3,20); WB.place(0,30,4); PB.players[0].frozenT=0; PB.items.length=0; PB.spawnItem('slow',30,4); PB.step(1)")
    sl = ev("[PB.players[0].slowT, PB.players[1].slowT]")
    check("[R4 速度] 减速道具: 对手 slowT≈3，自己 0", sl[0] == 0 and sl[1] > 2.9, sl)
    p2 = held("ArrowRight", "(()=>{const p=PB.players[1],x=p.x;PB.step(30);return (p.x-x)/PB.board.CELL})()")
    check("[R4 速度] 减速道具: 对手位移 = 0.55 倍", abs(p2 / base - .55) < .03, f"{p2 / base:.3f}")
    me = held("KeyD", "WB.move(0,30)")[0]                    # P1 keeps its state: not slowed
    check("[R4 速度] 减速道具: 拾取者自己速度不变", abs(me / base - 1) < .03, f"{me / base:.3f}")
    # speed + slow stack multiplicatively
    stack = run(0, "KeyD", 3, 15, setup="PB.players[0].speedT=3; PB.players[0].slowT=3")
    check("[R4 速度] 加速+减速叠加 = 1.7×0.55", abs(stack / base - .935) < .03, f"{stack / base:.3f}")
    # bear skill: rival within 5 cells slowed, rival further away not
    fresh("meadow", count=3, chars=("bear", "pig", "rabbit"))
    ev("WB.clear(14,10,30,20); WB.place(0,20,15); PB.players[0].cd=0; WB.park(1,23,15); WB.park(2,28,15)")
    ev("PB.useSkill(PB.players[0])")
    sl = ev("PB.players.map(p=>p.slowT)")
    check("[R4 速度] 白熊技能: 3 格内对手减速，8 格外不受影响，自己不减速", sl[1] >= 1.9 and sl[2] == 0 and sl[0] == 0, sl)
    ev("PB.players[1].frozenT=0")
    p2 = held("ArrowRight", "(()=>{const p=PB.players[1],x=p.x;PB.step(30);return (p.x-x)/PB.board.CELL})()")
    check("[R4 速度] 白熊技能: 被减速的对手位移 = 0.55 倍", abs(p2 / base - .55) < .03, f"{p2 / base:.3f}")
    inv("速度道具")

    # =============================================================== R1 items
    fresh("lake")
    types, bad = set(), []
    for _ in range(60):
        it = ev("""(()=>{PB.items.length=0; PB.spawnItem(); const it=PB.items[0]; if(!it) return null; const b=PB.board;
            return [it.type, PB.half[2*WB.idx(it.cx,it.cy)]!==255, Math.min(...PB.players.map(p=>Math.hypot(p.x-it.x,p.y-it.y)))/b.CELL]})()""")
        if not it: bad.append("none"); continue
        types.add(it[0])
        if not it[1] or it[2] < 4: bad.append(it)
    check("[R1 道具] 随机道具 60 次: 5 种都出现", types == {"speed", "bomb", "freeze", "slow", "brush"}, sorted(types))
    check("[R1 道具] 随机道具都落在地面上、离玩家 ≥4 格（湖泊关）", not bad, bad[:3])
    fresh("meadow")
    ev("PB.step(470)")                                       # 7.8 s: just before the first timed item
    n0 = ev("PB.items.length"); ev("PB.step(30)"); n1 = ev("PB.items.length")
    ev("PB.step(60*40)"); n2 = ev("PB.items.length")
    check("[R1 道具] 开局 8 秒刷出第一个道具，之后最多同时 4 个", n0 == 0 and n1 == 1 and 1 <= n2 <= 4, [n0, n1, n2])
    fresh("meadow")
    ev("WB.clear(4,4,18,16); WB.park(1,36,27); WB.place(0,10,10); WB.lockTo(11,10,2); PB.items.length=0; PB.spawnItem('bomb',10,10); PB.step(1)")
    own = ev("WB.owned(6,6,14,14,1)")
    rel = {(x - 10, y - 10) for x, y in own}
    want = {(dx, dy) for dx in range(-2, 3) for dy in range(-2, 3)} - {(1, 0)}
    check("[R1 道具] 炸弹: 涂满 5x5，跳过对手锁定格", rel == want and ev("PB.locked[WB.idx(11,10)]") == 2, f"{len(rel)} cells")
    check("[R1 道具] 道具拾取后消失", ev("PB.items.length") == 0)
    # brush: 3x3 stamp at every newly entered cell, for 4 s
    ev("WB.clear(2,1,20,8); WB.place(0,4,4); PB.items.length=0; PB.spawnItem('brush',4,4); PB.step(1)")
    bt = ev("PB.players[0].brushT")
    held("KeyD", "WB.move(0,40)")                             # 5 cells
    fx = ev("WB.cell(PB.players[0])[0]")
    rows = [ev(f"WB.owned(4,{y},{fx},{y},1).length") for y in (3, 4, 5)]
    check("[R1 道具] 刷子: brushT≈4，移动时留下 3 格宽的带", bt > 3.9 and all(r >= fx - 4 for r in rows), f"brushT={bt:.2f} x->{fx} rows={rows}")
    ev("PB.step(250)")                                       # brush over
    ev("WB.clear(2,10,20,16); WB.place(0,4,13)"); held("KeyD", "WB.move(0,40)")
    rows = [ev(f"WB.owned(2,{y},20,{y},1).length") for y in (12, 13, 14)]
    check("[R1 道具] 刷子 4 秒后失效，只涂 1 格宽", rows[0] == 0 and rows[2] == 0 and rows[1] >= 5, rows)
    # freeze: rival can neither move nor use a skill
    ev("WB.place(1,4,22); WB.place(0,30,6); PB.items.length=0; PB.spawnItem('freeze',30,6); PB.step(1); PB.players[1].cd=0")
    fz = ev("[PB.players[0].frozenT, PB.players[1].frozenT]")
    d = held("ArrowRight", "WB.move(1,30)")[0]
    check("[R1 道具] 冰冻: 对手 2 秒不能动，自己不受影响", fz[0] == 0 and fz[1] > 1.9 and d == 0, f"{fz} moved {d}")
    check("[R1 道具] 冰冻: 被冻住时不能放技能", ev("PB.useSkill(PB.players[1])") is False)
    ev("PB.step(100)"); d = held("ArrowRight", "WB.move(1,30)")[0]
    check("[R1 道具] 冰冻 2 秒后解除", abs(d / base - 1) < .03, f"{d:.2f}")
    # an item is taken by one player only
    ev("WB.place(0,20,20); WB.place(1,20,24); PB.items.length=0; PB.spawnItem('speed',20,20); PB.step(1); WB.place(1,20,20); PB.players[1].speedT=0; PB.step(1)")
    check("[R1 道具] 同一个道具只能被拾取一次", ev("[PB.players[0].speedT>2.9, PB.players[1].speedT===0]") == [True, True])
    inv("道具")

    # =============================================================== R2 random 3rd colour (grey ink)
    fresh("meadow")
    ink = [ev("PB.counts[9]")]
    ev("PB.step(175)"); ink.append(ev("PB.counts[9]"))      # 2.92 s
    ev("PB.step(10)"); ink.append(ev("PB.counts[9]"))       # 3.08 s
    check("[R2 墨渍] 开局 3 秒自动泼第一片墨渍", ink[0] == 0 and ink[1] == 0 and ink[2] > 10, ink)
    ev("(()=>{const b=PB.board;for(let i=0;i<b.TOTAL;i++)if(PB.full(i)===9)PB.paintCell(i%b.COLS,(i/b.COLS)|0,0,{force:true});})()")
    ev("PB.step(60*10.8)"); mid = ev("PB.counts[9]")
    ev("PB.step(30)"); later = ev("PB.counts[9]")
    check("[R2 墨渍] 之后每 11 秒再泼一片", mid == 0 and later > 10, [ink[2], mid, later])
    # whole board painted by P1, every other cell locked to P2: ink must cover only P1's unlocked cells
    ev("""(()=>{const b=PB.board; WB.park(0,1,1); WB.park(1,38,28);
        for(let y=0;y<b.ROWS;y++)for(let x=0;x<b.COLS;x++){const i=y*b.COLS+x; if(PB.half[2*i]===255)continue;
          PB.hard[i]=0; PB.lockTile[i]=0; PB.locked[i]=0; PB.paintCell(x,y,0,{force:true});
          if((x+y)%2) WB.lockTo(x,y,2); else PB.paintCell(x,y,1,{force:true});} PB.lines.length=0;})()""")
    c0 = ev("PB.counts.slice()"); locked0 = ev("Array.from(PB.locked)")
    for _ in range(5): ev("PB.spawnInk()")
    c1 = ev("PB.counts.slice()")
    lk_ok = ev(f"(()=>{{const l0={json.dumps(locked0)};return l0.every((v,i)=>!v||(PB.locked[i]===v&&PB.full(i)===v))}})()")
    check("[R2 墨渍] 墨渍覆盖了玩家颜色: counts[9] 增加量 = P1 减少量", c1[9] > 20 and c1[9] - c0[9] == c0[1] - c1[1], f"ink {c0[9]}->{c1[9]} P1 {c0[1]}->{c1[1]}")
    check("[R2 墨渍] 墨渍不覆盖锁定格 (P2 的锁定格一个不少)", lk_ok and c1[2] == c0[2], f"P2 {c0[2]}->{c1[2]}")
    cell = ev("(()=>{const b=PB.board;for(let i=0;i<b.TOTAL;i++)if(PB.full(i)===9&&!PB.locked[i])return [i%b.COLS,(i/b.COLS)|0];})()")
    r = ev(f"[PB.paintCell({cell[0]},{cell[1]},1), PB.full(WB.idx({cell[0]},{cell[1]}))]")
    check("[R2 墨渍] 墨渍格可以被玩家重新涂掉", r == [True, 1], r)
    inv("墨渍")
    # ink also wipes a half-finished second coat on a wooden tile
    fresh("meadow")
    r = ev("""(()=>{const b=PB.board; WB.park(1,36,27); WB.clear(0,0,39,29); for(let y=0;y<b.ROWS;y++)for(let x=0;x<b.COLS;x++)PB.hard[y*b.COLS+x]=1;
        WB.place(0,1,1); for(let y=0;y<b.ROWS;y++)for(let x=0;x<b.COLS;x++)if(x>6||y>6)PB.paintCell(x,y,1,{hit:true,quiet:true});
        PB.spawnInk(); let n=0,ok=0; for(let i=0;i<b.TOTAL;i++) if(PB.full(i)===9){ n++; const x=i%b.COLS,y=(i/b.COLS)|0;
          if(!PB.paintCell(x,y,1,{hit:true,quiet:true}) && PB.paintCell(x,y,1,{hit:true,quiet:true})) ok++; }
        for(let i=0;i<b.TOTAL;i++) PB.hard[i]=0; return [n,ok];})()""")
    check("[R2 墨渍] 墨渍清掉木地板上的第一遍，之后仍要涂两遍", r[0] > 0 and r[0] == r[1], r)

    # =============================================================== R7 bonus lines
    fresh("meadow")
    ls = ev("PB.lines.map(l=>l.cells)"); bd = ev("PB.board")
    def line_ok(cells):
        xy = [(c % bd["COLS"], c // bd["COLS"]) for c in cells]
        adj = all(abs(a[0] - b2[0]) + abs(a[1] - b2[1]) == 1 for a, b2 in zip(xy, xy[1:]))
        return 6 <= len(cells) <= 8 and len(set(cells)) == len(cells) and adj
    check("[R7 奖励线] 开局 2 条，每条 6~8 格、首尾相连不重复", len(ls) == 2 and all(line_ok(c) for c in ls), [len(c) for c in ls])
    check("[R7 奖励线] 线不在木地板、锁定格、洞上，两条互不重叠",
          ev("PB.lines.every(l=>l.cells.every(i=>!PB.hard[i]&&!PB.lockTile[i]&&!PB.locked[i]&&PB.half[2*i]!==255))")
          and len(set(ls[0]) & set(ls[1])) == 0)
    ev("WB.parkAway()")
    ln = ls[0]; cs = [(c % bd["COLS"], c // bd["COLS"]) for c in ln]
    # a rival lock right next to the line must survive the bonus band
    nb = ev(f"""(()=>{{const b=PB.board,L={json.dumps(ln)};for(const i of L)for(const [dx,dy] of [[0,1],[1,0],[0,-1],[-1,0]]){{
        const x=i%b.COLS+dx,y=((i/b.COLS)|0)+dy,j=y*b.COLS+x; if(x<0||y<0||x>=b.COLS||y>=b.ROWS||L.includes(j)||PB.half[2*j]===255||PB.lockTile[j])continue;
        WB.lockTo(x,y,2); return [x,y];}}}})()""")
    for x, y in cs[:-1]: ev(f"PB.paintCell({x},{y},1)")
    ev("PB.step(1)")
    check("[R7 奖励线] 差一格没涂满: 不触发、不锁定", len(ev("PB.lines")) == 2 and ev(f"PB.locked[{ln[0]}]") == 0)
    ev(f"PB.paintCell({cs[-1][0]},{cs[-1][1]},1); PB.step(1)")
    r = ev(f"""(()=>{{const b=PB.board,L={json.dumps(ln)};let lk=0,band=0,miss=[];
        for(const i of L){{ if(PB.locked[i]===1&&PB.full(i)===1) lk++;
          for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){{const x=i%b.COLS+dx,y=((i/b.COLS)|0)+dy; if(x<0||y<0||x>=b.COLS||y>=b.ROWS)continue;
            const j=y*b.COLS+x; if(PB.half[2*j]===255||(PB.locked[j]&&PB.locked[j]!==1))continue; if(PB.full(j)===1)band++; else miss.push([x,y]);}}}}
        return [PB.lines.length, lk, band, miss]}})()""")
    check("[R7 奖励线] 涂满整条: 线消失、线上格子全部锁定给 P1", r[0] == 1 and r[1] == len(ln), r[:2])
    check("[R7 奖励线] 涂满整条: 周围一圈全部涂成 P1", r[2] > 0 and not r[3], r[3][:5])
    check("[R7 奖励线] 奖励带不覆盖对手锁定格", ev(f"PB.locked[WB.idx({nb[0]},{nb[1]})]===2 && PB.full(WB.idx({nb[0]},{nb[1]}))===2"), nb)
    rv = ev(f"[PB.paintCell({cs[0][0]},{cs[0][1]},2), PB.paintCell({cs[0][0]},{cs[0][1]},2,{{force:true}})]")
    check("[R7 奖励线] 完成后的线对手涂不掉", rv == [False, False], rv)
    ev("PB.step(250)")                                       # lines come back 4 s later
    ls2 = ev("PB.lines.map(l=>l.cells)")
    check("[R7 奖励线] 4 秒后补一条新线，新线同样合法", len(ls2) == 2 and all(line_ok(c) for c in ls2), [len(c) for c in ls2])
    # half-painted / ink cell on the line: no bonus until it is really full
    fresh("meadow"); ev("WB.parkAway()")
    ln = ev("PB.lines[0].cells"); cs = [(c % bd["COLS"], c // bd["COLS"]) for c in ln]
    for x, y in cs[1:]: ev(f"PB.paintCell({x},{y},1)")
    ev(f"PB.paintHalf({cs[0][0]},{cs[0][1]},0,1); PB.step(1)")
    check("[R7 奖励线] 只涂了半格: 不算涂满", ev(f"PB.lines.some(l=>l.cells[0]==={ln[0]})") and ev(f"PB.locked[{ln[1]}]") == 0)
    ev(f"PB.paintCell({cs[2][0]},{cs[2][1]},9,{{force:true}}); PB.paintHalf({cs[0][0]},{cs[0][1]},1,1); PB.step(1)")
    check("[R7 奖励线] 线上有一格墨渍: 不算涂满", ev(f"PB.lines.some(l=>l.cells[0]==={ln[0]})"))
    ev(f"PB.paintCell({cs[2][0]},{cs[2][1]},1); PB.step(1)")
    check("[R7 奖励线] 补完半格和墨渍后触发", not ev(f"PB.lines.some(l=>l.cells[0]==={ln[0]})") and ev(f"PB.locked[{ln[0]}]") == 1)
    inv("奖励线")
    # a line never starts on a cell hidden behind a tall wall (rock: 1 row, brick wall: 3 rows), like locks and items
    for st in ["random", "meadow", "lake", "cross", "stones", "mini", "corridor"]:
        r = ev(f"""(()=>{{ PB.sel.stage='{st}'; let bad=[], hid=0, n=0;
            for(let k=0;k<60;k++){{ PB.resetGame(); const b=PB.board;
              for(let y=0;y<b.ROWS;y++)for(let x=0;x<b.COLS;x++) if(PB.half[2*WB.idx(x,y)]!==255 && PB.hiddenCell(x,y)) hid++;
              for(const l of PB.lines){{ n++; for(const i of l.cells) if(PB.hiddenCell(i%b.COLS,(i/b.COLS)|0)) bad.push([k,i%b.COLS,(i/b.COLS)|0]); }} }}
            return [n, hid, bad]; }})()""")
        check(f"[R7 奖励线] {st} 开局 60 次: 奖励线没有一格在高墙 / 岩石后面被挡住", r[0] >= 100 and not r[2],
              f"lines={r[0]} hidden floor cells (sum over 60 boards)={r[1]} bad={r[2][:4]}")

    # =============================================================== R8 cells that can't be painted over
    fresh("meadow", chars=("pig", "elephant"))
    ev("WB.park(0,1,1); WB.park(1,38,28); WB.clear(10,3,30,27)")
    r = ev("[WB.lockTo(20,10,1), PB.full(WB.idx(20,10))]")
    check("[R8 锁定格] 第一个涂到的人锁定", r == [1, 1], r)
    c0 = ev("PB.counts.slice()")
    r = ev("[PB.paintCell(20,10,2), PB.paintCell(20,10,2,{force:true,hit:true}), PB.paintHalf(20,10,0,2), PB.paintHalf(20,10,1,2)]")
    check("[R8 锁定格] 对手普通涂 / 强制涂 / 半格涂都失败，counts 不变", r == [False] * 4 and ev("PB.counts.slice()") == c0, r)
    ev("WB.place(1,21,10); PB.items.length=0; PB.spawnItem('bomb',21,10); PB.step(1); WB.park(1,38,28)")
    check("[R8 锁定格] 对手的炸弹改不了", ev("[PB.locked[WB.idx(20,10)],PB.full(WB.idx(20,10)),PB.full(WB.idx(19,10))]") == [1, 1, 2])
    for ch in ["pig", "bear", "panda", "cat"]:
        ev(f"(()=>{{WB.place(1,20,11); const q=PB.players[1]; q.ch='{ch}'; q.cd=0; q.mdx=1; q.mdy=0; PB.useSkill(q); PB.step(40); WB.park(1,38,28);}})()")
        check(f"[R8 锁定格] 对手的技能({ch})改不了", ev("[PB.locked[WB.idx(20,10)],PB.full(WB.idx(20,10))]") == [1, 1])
    ev("PB.players[1].ch='elephant'")
    # rival encloses a region holding P1's locked cell: everything else is captured, the lock stays
    r = ev("""(()=>{ WB.clear(14,19,26,27); WB.lockTo(20,23,1); PB.paintCell(19,23,1);
        for(let x=17;x<=23;x++){PB.paintCell(x,20,2);PB.paintCell(x,26,2);} for(let y=20;y<=26;y++){PB.paintCell(17,y,2);PB.paintCell(23,y,2);}
        const n=PB.checkEnclose(2); return [n, PB.full(WB.idx(20,23)), PB.locked[WB.idx(20,23)], PB.full(WB.idx(19,23)), WB.owned(18,21,22,25,2).length]; })()""")
    check("[R8 锁定格] 对手圈地: 圈内其余 24 格被占，锁定格不变", r == [24, 1, 1, 2, 24], r)
    # half-painting: one half doesn't lock, both halves do
    r = ev("""(()=>{ const i=WB.idx(12,5), j=WB.idx(14,5); PB.lockTile[i]=1; PB.lockTile[j]=1;
        PB.paintHalf(12,5,0,1); const a=PB.locked[i]; PB.paintCell(12,5,2); const b2=PB.locked[i]; const c=PB.paintHalf(12,5,0,1);
        PB.paintHalf(14,5,0,1); PB.paintHalf(14,5,1,1); return [a,b2,c,PB.locked[j]]; })()""")
    check("[R8 锁定格] 只涂半格不锁定，涂满两半才锁定", r == [0, 2, False, 1], r)
    # an unlocked lock tile hit by ink stays a lock tile for the next painter
    r = ev("""(()=>{ const i=WB.idx(28,5); PB.lockTile[i]=1; PB.paintCell(28,5,9,{force:true}); const a=[PB.locked[i],PB.full(i)];
        PB.paintCell(28,5,2); return a.concat([PB.locked[i]]); })()""")
    check("[R8 锁定格] 墨渍盖住未锁定的锁格后，下一个涂的人仍会锁定", r == [0, 9, 2], r)
    inv("锁定格")

    # =============================================================== R9 character skills
    def skill_setup(ch, cx, cy, region, count=2):
        fresh("meadow", count=count, chars=(ch, "pig" if ch == "elephant" else "elephant"))
        ev(f"(()=>{{WB.park(1,38,28); WB.clear({','.join(map(str, region))}); WB.place(0,{cx},{cy}); const p=PB.players[0]; p.cd=0; p.mdx=1; p.mdy=0; p.face=1;}})()")
    # pig: round stamp of exactly 21 cells
    skill_setup("pig", 12, 8, (6, 2, 18, 14))
    ev("PB.useSkill(PB.players[0])")
    rel = {(x - 12, y - 8) for x, y in ev("WB.owned(6,2,18,14,1)")}
    want = {(dx, dy) for dx in range(-2, 3) for dy in range(-2, 3) if dx * dx + dy * dy <= 6.76}
    check("[R9 技能] 小猪: 圆形 21 格，5x5 的四个角不涂", rel == want and len(want) == 21, f"{len(rel)} cells")
    check("[R9 技能] 冷却中不能再放", ev("[PB.players[0].cd>7.9, PB.useSkill(PB.players[0])]") == [True, False])
    ev("PB.step(60*8+2)")
    check("[R9 技能] 冷却 8 秒后可以再放", ev("PB.useSkill(PB.players[0])") is True)
    # pig over a rival-locked cell
    ev("WB.clear(20,2,30,12); WB.lockTo(25,7,2); WB.place(0,24,7); PB.players[0].cd=0; PB.useSkill(PB.players[0])")
    check("[R9 技能] 技能不覆盖对手锁定格", ev("[PB.full(WB.idx(25,7)), WB.owned(20,2,30,12,1).length]") == [2, 20])
    # elephant: dash ~7 cells right, 3-wide stripe
    skill_setup("elephant", 5, 20, (2, 15, 18, 25))
    ev("PB.useSkill(PB.players[0]); PB.step(20)")
    own = ev("WB.owned(2,15,18,25,1)"); fx = ev("WB.cell(PB.players[0])[0]")
    rows = {y: {x for x, yy in own if yy == y} for y in range(15, 26)}
    ok = (11 <= fx <= 13 and set(range(5, 12)) <= rows[20] and set(range(6, 12)) <= rows[19] and set(range(6, 12)) <= rows[21]
          and all(not rows[y] for y in rows if y not in (19, 20, 21)))
    check("[R9 技能] 小象: 向前冲 7 格，留下 3 格宽的带", ok, f"x->{fx} rows19-21={[len(rows[y]) for y in (19, 20, 21)]}")
    # rabbit: hop 5 cells, nothing painted in the air, giant (2x) tetromino on landing
    skill_setup("rabbit", 12, 15, (3, 6, 26, 24))
    ev("PB.step(1); WB.snap(); PB.useSkill(PB.players[0]); PB.step(10)")
    air = ev("[!!PB.players[0].hop, WB.diff(1).length]")
    ev("PB.step(20)")
    land = ev("WB.cell(PB.players[0])"); own = {tuple(c) for c in ev("WB.owned(3,6,26,24,1)")} - {(12, 15)}
    if len(own) == 17: own.discard(tuple(land))
    xs, ys = min(x for x, _ in own), min(y for _, y in own)
    blocks = {((x - xs) // 2, (y - ys) // 2) for x, y in own}
    full_blocks = all(sum(((x - xs) // 2, (y - ys) // 2) == bk for x, y in own) == 4 for bk in blocks)
    conn = all(any(abs(a[0] - c[0]) + abs(a[1] - c[1]) == 1 for c in blocks) for a in blocks)
    check("[R9 技能] 兔兔: 空中不涂色", air == [True, 0], air)
    check("[R9 技能] 兔兔: 向前跳 5 格", land == [17, 15], land)
    check("[R9 技能] 兔兔: 落地涂出 16 格的大号俄罗斯方块 (4 个 2x2)", len(own) == 16 and len(blocks) == 4 and full_blocks and conn, f"{len(own)} cells blocks={sorted(blocks)}")
    # chick: egg, then a 17-cell flower after 1.2 s
    skill_setup("chick", 30, 8, (24, 2, 36, 14))
    ev("PB.step(1); PB.useSkill(PB.players[0]); PB.step(36)")
    pre = ev("[PB.eggs.length, WB.owned(24,2,36,14,1).length]")
    ev("PB.step(40)")
    rel = {(x - 30, y - 8) for x, y in ev("WB.owned(24,2,36,14,1)")}
    want = {(0, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)} | {(s * k, 0) for k in (1, 2, 3) for s in (1, -1)} | {(0, s * k) for k in (1, 2, 3) for s in (1, -1)}
    check("[R9 技能] 小鸡: 先下蛋，孵化前不涂", pre == [1, 1], pre)
    check("[R9 技能] 小鸡: 1.2 秒后开出 17 格的花", rel == want and ev("PB.eggs.length") == 0, f"{len(rel)} cells")
    # penguin: 2 s slide, 1.35x speed, 3-wide trail
    skill_setup("penguin", 6, 25, (3, 21, 25, 29))
    ev("PB.useSkill(PB.players[0])")
    dx = held("KeyD", "WB.move(0,30)")[0]; fx = ev("WB.cell(PB.players[0])[0]")
    rows = [set(x for x, _ in ev(f"WB.owned(3,{y},25,{y},1)")) for y in (24, 25, 26)]
    check("[R9 技能] 企鹅: 滑行时速度 1.35 倍", abs(dx / base - 1.35) < .03, f"{dx / base:.3f}")
    check("[R9 技能] 企鹅: 留下 3 格宽的带", set(range(7, fx)) <= rows[0] and set(range(6, fx + 1)) <= rows[1] and set(range(7, fx)) <= rows[2], f"x->{fx}")
    # panda: 3x3 stamp, the centre plus (5 cells) locked
    skill_setup("panda", 20, 8, (15, 3, 25, 13))
    ev("PB.useSkill(PB.players[0])")
    rel = {(x - 20, y - 8) for x, y in ev("WB.owned(15,3,25,13,1)")}
    lk = ev("(()=>{const r=[];for(let y=3;y<=13;y++)for(let x=15;x<=25;x++)if(PB.locked[WB.idx(x,y)]===1)r.push([x-20,y-8]);return r})()")
    check("[R9 技能] 熊猫: 涂 3x3", rel == {(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}, f"{len(rel)} cells")
    check("[R9 技能] 熊猫: 中间十字 5 格锁定，四角不锁", {tuple(c) for c in lk} == {(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)}, lk)
    check("[R9 技能] 熊猫锁的格子对手涂不掉，四角可以", ev("[PB.paintCell(21,8,2), PB.paintCell(21,9,2)]") == [False, True])
    # cat: 2-wide "\" band with half-cell triangles on both edges
    skill_setup("cat", 20, 15, (10, 6, 30, 24))
    ev("PB.useSkill(PB.players[0])")
    full_ = {(x - 20, y - 15) for x, y in ev("WB.owned(10,6,30,24,1)")}
    halves = {(x - 20, y - 15, w) for x, y, w in ev("WB.halfs(10,6,30,24,1)")}
    want_full = {(t, t) for t in range(-6, 7)} | {(t + 1, t) for t in range(-6, 7)}
    want_half = {(t + 2, t, 1) for t in range(-6, 7)} | {(t, t + 1, 0) for t in range(-6, 7)}
    check("[R9 技能] 小猫: 斜向 2 格宽的带 (26 个整格)", full_ == want_full, f"{len(full_)} full")
    check("[R9 技能] 小猫: 带的两边是半格三角 (右侧左下半、左侧右上半各 13 个)", halves == want_half, f"{len(halves)} halves")
    # bear: 4x4 block
    skill_setup("bear", 20, 15, (14, 9, 26, 21))
    ev("PB.useSkill(PB.players[0])")
    rel = {(x - 20, y - 15) for x, y in ev("WB.owned(14,9,26,21,1)")}
    check("[R9 技能] 白熊: 涂 4x4", rel == {(dx, dy) for dx in range(-2, 2) for dy in range(-2, 2)}, f"{len(rel)} cells")
    check("[R9 技能] 冻住时不能放技能", ev("(()=>{const p=PB.players[0]; p.cd=0; p.frozenT=1; const r=PB.useSkill(p); p.frozenT=0; return r})()") is False)
    inv("技能")

    # =============================================================== R10 cells that need two coats
    fresh("meadow")
    ev("WB.park(1,38,28); WB.clear(14,10,28,18); for(const [x,y] of [[20,14],[21,14],[20,15],[21,15]]) PB.hard[WB.idx(x,y)]=1; WB.place(0,17,14)")
    held("KeyD", "WB.move(0,48)")                             # walk 6 cells right over the tile
    r1 = ev("[PB.full(WB.idx(20,14)), PB.full(WB.idx(21,14)), PB.full(WB.idx(22,14)), WB.cell(PB.players[0])[0]]")
    check("[R10 木地板] 走过一遍: 木地板不变色，普通格变色", r1[0] != 1 and r1[1] != 1 and r1[2] == 1, r1)
    held("KeyA", "WB.move(0,48)")                             # and back
    r2 = ev("[PB.full(WB.idx(20,14)), PB.full(WB.idx(21,14))]")
    check("[R10 木地板] 第二遍走过: 变色", r2 == [1, 1], r2)
    ev("WB.place(0,20,15); PB.players[0].lastCell=-1; PB.step(60)")
    check("[R10 木地板] 站在木地板上不动不算第二遍", ev("PB.full(WB.idx(20,15))") != 1)
    r = ev("""(()=>{const c=[[24,11]]; PB.hard[WB.idx(24,11)]=1; const o={hit:true,quiet:true};
        return [PB.paintCell(24,11,1,o), PB.paintCell(24,11,2,o), PB.paintCell(24,11,1,o), PB.full(WB.idx(24,11)), PB.paintCell(24,11,1,o), PB.full(WB.idx(24,11))]})()""")
    check("[R10 木地板] 换人涂要重新计数 (A 一遍、B 一遍、A 一遍仍不变色)", r == [False, False, False, 0, True, 1], r)
    r = ev("""(()=>{const o={hit:true,quiet:true}; return [PB.paintCell(24,11,2,o), PB.full(WB.idx(24,11)), PB.paintCell(24,11,2,o), PB.full(WB.idx(24,11))]})()""")
    check("[R10 木地板] 对手的木地板也要涂两遍才抢得到", r == [False, 1, True, 2], r)
    r = ev("""(()=>{ PB.hard[WB.idx(26,11)]=1; return [PB.paintCell(26,11,1), PB.paintCell(26,11,1,{hit:false})]; })()""")
    check("[R10 木地板] 不算一遍的涂法 (无 hit) 涂不上", r == [False, False], r)
    # one stamp = one coat (pig, bomb)
    ev("(()=>{WB.clear(4,20,14,28); PB.hard[WB.idx(9,23)]=1; WB.place(0,9,24); const p=PB.players[0]; p.ch='pig'; p.cd=0; PB.useSkill(p);})()")
    check("[R10 木地板] 小猪的技能盖章当下只算一遍", ev("PB.full(WB.idx(9,23))") != 1 and ev("WB.owned(4,20,14,28,1).length") == 20)
    ev("WB.clear(4,20,14,28); PB.hard[WB.idx(9,25)]=1; PB.hard[WB.idx(11,26)]=1; WB.place(0,9,24); PB.items.length=0; PB.spawnItem('bomb',9,24); PB.step(1)")
    r = ev("[PB.full(WB.idx(11,26)), PB.full(WB.idx(9,25)), WB.owned(4,20,14,28,1).length]")
    check("[R10 木地板] 炸弹边缘上的木地板炸一次只算一遍", r[0] != 1, r)
    # (was B3) a hard cell inside a stamp is surrounded by the stamp, so checkEnclose captures it (force) the same frame.
    # Rule, not a bug: the project owner decided to keep it (prompt #23) - an enclosure takes a wooden tile in one go.
    check("[R10 木地板] 圈地会一次占下被围住的木地板 (炸弹中间的木地板同一帧被圈下；项目主人 prompt #23 的决定)", r[1] == 1, r)
    # (was B4) consecutive 3x3 brush stamps overlap, so one walk past a hard cell used to give it 2-3 coats
    ev("WB.clear(2,1,16,8); PB.hard[WB.idx(7,3)]=1; WB.place(0,3,4); PB.items.length=0; PB.spawnItem('brush',3,4); PB.step(1)")
    held("KeyD", "WB.move(0,40)")
    r = ev("[PB.full(WB.idx(6,3)), PB.full(WB.idx(7,3)), WB.cell(PB.players[0])[0]]")
    check("[R10 木地板] 刷子从旁边走过一遍，旁边的木地板只算一遍", r[0] == 1 and r[2] >= 8 and r[1] != 1, r)
    # coats per cell in a rectangle: 2 = fully P1's, 1 = P1's first coat, 0 = nothing from P1
    ev("""WB.coats = (x0,y0,x1,y1) => { const r={}; for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){ const i=WB.idx(x,y); if(PB.half[2*i]===255) continue;
        r[x+','+y] = PB.full(i)===1 ? 2 : (PB.hardBy[i]===1 ? PB.hardHits[i] : 0); } return r; };
        WB.allHard = (x0,y0,x1,y1) => { WB.clear(x0,y0,x1,y1); for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++) PB.hard[WB.idx(x,y)]=1; };""")
    # brush + knock-back: P1 walks right with a brush over wooden floor, P2 bumps it two rows down mid-walk.
    # The jump in position must not give any cell a second coat (brushAt is compared by position).
    fresh("meadow")
    r = ev("""(()=>{ WB.allHard(2,1,22,10); WB.park(1,36,27); WB.place(0,4,3); const p=PB.players[0]; p.brushT=4; p.brushAt=null; return WB.cell(p)[1]; })()""")
    y0 = r
    r = held("KeyD", """(()=>{ const p=PB.players[0], q=PB.players[1], b=PB.board; PB.step(16);
        q.x=p.x; q.y=p.y-b.PR*1.2; q.ox=q.x; q.oy=q.y; q.frozenT=1e9; PB.step(1); WB.park(1,36,27); PB.step(30);
        const c=WB.coats(2,1,22,10), v=Object.values(c);
        return [WB.cell(p), v.filter(n=>n===1).length, Object.keys(c).filter(k=>c[k]>=2), Object.keys(c).filter(k=>c[k]&&+k.split(',')[1]>=6).length]; })()""")
    check("[R10 木地板] 刷子走到一半被撞飞两排后继续走: 每格木地板只算一遍", r[0][1] >= y0 + 2 and r[1] >= 30 and not r[2] and r[3] > 0,
          f"cell {r[0]} (start row {y0}), one coat={r[1]}, two coats={r[2][:6]}, coated rows>=6: {r[3]}")
    # brush + rabbit hop: the landing tetromino is the landing spot's coat; the brush adds none on top of it in that
    # frame, and walking on from the landing counts only the newly covered column. Same hop twice (Math.random
    # pinned so the tetromino is the same), with and without a brush, compared cell by cell.
    def hop_run(brush):
        fresh("meadow", chars=("rabbit", "elephant"))
        return ev(f"""(()=>{{ WB.allHard(3,6,26,24); WB.park(1,38,28); WB.place(0,12,15); const p=PB.players[0];
            p.cd=0; p.mdx=1; p.mdy=0; p.face=1; p.brushT={4 if brush else 0}; p.brushAt=null;
            const rnd=Math.random; Math.random=()=>.5;
            try {{ PB.useSkill(p); let n=0; while(p.hop && n<60){{ PB.step(1); n++; }}
              const land=WB.cell(p), a=WB.coats(3,6,26,24); return [land, a, p.brushAt]; }} finally {{ Math.random=rnd; }} }})()""")
    def walk_on():
        return held("KeyD", "(()=>{const r=Math.random; Math.random=()=>.5; try{ PB.step(6); return [WB.cell(PB.players[0]), WB.coats(3,6,26,24)]; } finally{ Math.random=r; }})()")
    la, ca, _ = hop_run(False)
    lb, cb, bat = hop_run(True); wb = walk_on()
    centre = f"{la[0]},{la[1]}"
    foot_a = {k for k in ca if ca[k] and k != centre}; foot_b = {k for k in cb if cb[k] and k != centre}
    diff_walk = sorted((k, wb[1][k] - cb[k]) for k in cb if wb[1][k] != cb[k])
    want_walk = sorted((f"{la[0] + 2},{la[1] + d}", 1) for d in (-1, 0, 1))
    check("[R10 木地板] 刷子 + 兔兔跳跃: 落地那一帧只有俄罗斯方块的一遍，刷子不再叠加", la == lb and bat == la and foot_a == foot_b and max(cb.values()) <= 1,
          f"land {la}/{lb} brushAt={bat} tetromino cells {len(foot_a)}/{len(foot_b)} max coats={max(cb.values())}")
    check("[R10 木地板] 刷子 + 兔兔跳跃: 落地后往前走一格，只有新盖到的一列各加一遍", wb[0] == [la[0] + 1, la[1]] and diff_walk == want_walk,
          f"walk to {wb[0]} extra={diff_walk}")
    inv("木地板 / 刷子")
    fresh("meadow")
    ev("WB.park(1,38,28); WB.place(0,17,14)")
    # (was B1) panda's skill used to repaint its centre plus with force:true, skipping the second coat
    ev("(()=>{WB.clear(15,20,25,28); PB.hard[WB.idx(21,24)]=1; WB.place(0,20,24); const q=PB.players[0]; q.ch='panda'; q.cd=0; PB.useSkill(q);})()")
    r = ev("[PB.full(WB.idx(21,24)), PB.locked[WB.idx(21,24)], PB.locked[WB.idx(20,24)], PB.locked[WB.idx(19,24)]]")
    check("[R10 木地板] 熊猫的技能放一次也只算一遍 (不能一次涂上木地板并锁定)，十字里的普通格照常锁定", r[0] != 1 and r[1:] == [0, 1, 1], r)
    ev("(()=>{const q=PB.players[0]; q.cd=0; PB.useSkill(q);})()")   # second cast on the same spot = second coat
    r = ev("[PB.full(WB.idx(21,24)), PB.locked[WB.idx(21,24)]]")
    check("[R10 木地板] 熊猫原地再放一次: 木地板涂上并锁定", r == [1, 1], r)
    # (was B2) a forced repaint (enclosure) must void the old painter's half-done coat on the tile
    r = ev("""(()=>{ WB.clear(28,20,38,28); const i=WB.idx(33,24); PB.hard[i]=1; const o={hit:true,quiet:true};
        PB.paintCell(33,24,2,o);                               // P2: first coat on the empty tile
        for(let x=31;x<=35;x++){PB.paintCell(x,22,1);PB.paintCell(x,26,1);} for(let y=22;y<=26;y++){PB.paintCell(31,y,1);PB.paintCell(35,y,1);}
        PB.checkEnclose(1); const cap=PB.full(i);              // P1 encloses the area: the tile becomes P1's
        const one=PB.paintCell(33,24,2,o); return [cap, one, PB.full(i)]; })()""")
    check("[R10 木地板] 圈地占下木地板后，对手之前的一遍作废 (仍要两遍)", r == [1, False, 1], r)
    inv("木地板")
    # the same through a bonus band: a wooden tile next to a line, coated once by P2, is painted P1 by P1's band
    fresh("meadow"); ev("WB.parkAway()")
    r = ev("""(()=>{ const b=PB.board, L=PB.lines[0].cells; let t=null;
        for(const i of L){ for(const [dx,dy] of [[0,1],[1,0],[0,-1],[-1,0]]){ const x=i%b.COLS+dx,y=((i/b.COLS)|0)+dy,j=y*b.COLS+x;
          if(x<0||y<0||x>=b.COLS||y>=b.ROWS||L.includes(j)||PB.half[2*j]===255||PB.lockTile[j]||PB.locked[j])continue;
          if(PB.lines.some(l=>l!==PB.lines[0]&&l.cells.includes(j)))continue; t=[x,y]; break; } if(t) break; }
        const [x,y]=t, j=WB.idx(x,y), o={hit:true,quiet:true}; PB.paintCell(x,y,0,{force:true}); PB.hard[j]=1;
        const first=PB.paintCell(x,y,2,o);                     // P2: first coat
        for(const i of L) PB.paintCell(i%b.COLS,(i/b.COLS)|0,1); PB.step(1);   // P1 finishes the line -> band paints the tile P1
        const band=PB.full(j), one=PB.paintCell(x,y,2,o), after=PB.full(j), two=PB.paintCell(x,y,2,o);
        return [first, band, one, after, two, PB.full(j)]; })()""")
    check("[R10 木地板] 奖励带占下木地板后，对手之前的一遍作废 (一遍不变色，两遍才抢到)", r == [False, 1, False, 1, True, 2], r)
    inv("木地板 / 奖励带")

    # =============================================================== R11 half cells
    fresh("meadow", chars=("pig", "elephant"))
    ev("WB.park(0,1,1); WB.park(1,38,28); WB.clear(2,14,30,27)")
    c0 = ev("PB.counts.slice()")
    r = ev("[PB.paintHalf(10,22,0,1), PB.half[2*WB.idx(10,22)], PB.half[2*WB.idx(10,22)+1], PB.full(WB.idx(10,22))]")
    c1 = ev("PB.counts.slice()")
    check("[R11 半格] 只涂右上半: half[2i]=P1，half[2i+1] 不变，整格算混合", r == [True, 1, 0, -1], r)
    check("[R11 半格] counts 以半格计: P1 +1，空地 -1", c1[1] - c0[1] == 1 and c0[0] - c1[0] == 1, f"{c0[:3]}->{c1[:3]}")
    r = ev("[PB.paintHalf(10,22,1,2), PB.half[2*WB.idx(10,22)], PB.half[2*WB.idx(10,22)+1], PB.paintHalf(10,22,0,1)]")
    c2 = ev("PB.counts.slice()")
    check("[R11 半格] 左下半可以给另一个人: 一格两色，重复涂同一半无效", r == [True, 1, 2, False] and c2[2] - c1[2] == 1 and c2[1] == c1[1], r)
    r = ev("[PB.paintCell(10,22,2), PB.full(WB.idx(10,22))]"); c3 = ev("PB.counts.slice()")
    check("[R11 半格] 整格涂会把两半都盖掉", r == [True, 2] and c3[1] == c2[1] - 1 and c3[2] == c2[2] + 1, r)
    ev("PB.hard[WB.idx(6,22)]=1; WB.lockTo(7,22,2)")
    check("[R11 半格] 木地板和对手锁定格都不能涂半格", ev("[PB.paintHalf(6,22,0,1), PB.paintHalf(7,22,1,1)]") == [False, False])
    # a ring with a half-painted cell is not closed; finishing the other half closes it
    r = ev("""(()=>{ for(let x=12;x<=16;x++){PB.paintCell(x,16,1);PB.paintCell(x,20,1);} for(let y=16;y<=20;y++){PB.paintCell(12,y,1);PB.paintCell(16,y,1);}
        PB.paintCell(14,16,0,{force:true}); PB.paintHalf(14,16,0,1); const a=PB.checkEnclose(1);
        PB.paintHalf(14,16,1,1); const b2=PB.checkEnclose(1); return [a,b2,WB.owned(13,17,15,19,1).length]; })()""")
    check("[R11 半格] 圈地时半格不算墙，补满另一半才圈住 9 格", r == [0, 9, 9], r)
    # rendering: the "\" split is drawn as an upper-right and a lower-left triangle
    ev("WB.clear(18,22,26,26); PB.paintHalf(22,24,0,1); PB.step(60)")
    bd = ev("PB.board"); lf = max(2, round(bd["CELL"] * .17)); x0, y0, C = bd["BX"] + 22 * bd["CELL"], bd["BY"] + 24 * bd["CELL"], bd["CELL"]
    dist = lambda a, c: sum((u - v) ** 2 for u, v in zip(a, c)) ** .5
    ur, ll = ev(f"WB.px({x0 + .8 * C},{y0 + .2 * C - lf})"), ev(f"WB.px({x0 + .2 * C},{y0 + .8 * C - lf})")
    check("[R11 半格] 画面: 右上三角是 P1 颜色，左下三角不是", dist(ur, PAINT["pig"]) < 30 and dist(ll, PAINT["pig"]) > 60, f"ur={ur} ll={ll}")
    ev("PB.paintHalf(22,24,1,2); PB.step(1)")
    ll = ev(f"WB.px({x0 + .2 * C},{y0 + .8 * C - lf})")
    check("[R11 半格] 画面: 左下三角涂给 P2 后显示 P2 颜色", dist(ll, PAINT["elephant"]) < 30, f"ll={ll}")
    shot("half_cell")
    inv("半格")

    # =============================================================== match ends while the rabbit is in the air
    # Find a hop whose path crosses water / a wall, stop the match on a frame where the rabbit is over it:
    # it must end up on its landing cell (checked at take-off), not in the hole.
    HOP_END = r"""(()=>{ const b=PB.board, p=PB.players[0], C=b.CELL, isV=(x,y)=>x<0||y<0||x>=b.COLS||y>=b.ROWS||PB.half[2*WB.idx(x,y)]===255;
        const cellAt=(px,py)=>[Math.floor((px-b.BX)/C), Math.floor((py-b.BY)/C)];
        for(let y=1;y<b.ROWS-1;y++) for(let x=1;x<b.COLS-1;x++) for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){
          if(isV(x,y) || !isV(x+dx,y+dy)) continue;
          WB.place(0,x,y); p.cd=0; p.mdx=dx; p.mdy=dy; p.face=dx||1;
          if(!PB.useSkill(p)) continue; const h=p.hop;
          for(let n=2;n<22;n++){ const k=Math.min(1,n/60/h.dur), e=1-Math.pow(1-k,2), c=cellAt(h.fx+(h.tx-h.fx)*e, h.fy+(h.ty-h.fy)*e);
            if(!isV(...c)) continue;
            PB.step(n-1);
            const k2=Math.min(1,(h.t+1/60)/h.dur), e2=1-Math.pow(1-k2,2), mid=cellAt(h.fx+(h.tx-h.fx)*e2, h.fy+(h.ty-h.fy)*e2);
            const to=cellAt(h.tx,h.ty); PB.timeLeft=1e-6; PB.step(1);
            const at=WB.cell(p);
            return {from:[x,y], mid, midVoid:isV(...mid), to, at, atVoid:isV(...at), state:PB.state, hop:!!p.hop, onTarget:p.x===h.tx&&p.y===h.ty};
          }
          p.hop=null; }
        return null; })()"""
    def hop_end(st):
        fresh(st, chars=("rabbit", "elephant"))
        ev("WB.park(1, ...(()=>{const c=WB.cell(PB.players[1]);return c})())")
        return ev(HOP_END)
    for st, runs in [("stones", 2), ("random", 8)]:
        found = 0
        for k in range(runs):
            r = hop_end(st)
            if not r: continue
            found += 1
            check(f"[比赛结束] {st} #{k + 1}: 兔兔在水 / 墙上方时比赛结束，落在起跳时选好的落点上",
                  r["midVoid"] and r["state"] == "over" and not r["hop"] and r["onTarget"] and not r["atVoid"] and r["at"] == r["to"],
                  f'from {r["from"]} over {r["mid"]} (void={r["midVoid"]}) -> at {r["at"]} target {r["to"]}')
        check(f"[比赛结束] {st}: {runs} 局里找到能跨过水 / 墙的跳跃", found >= (runs + 1) // 2, f"{found}/{runs}")

    # =============================================================== low frame rate (long frames are split into <= 1/40 s steps)
    # PB.step(n, dt) runs n frames of length dt through the same advance(dt) as the real loop, so a 10 / 15 / 20 fps
    # frame is simulated exactly as a slow machine would run it.
    DASH = r"""(dt => { const p = PB.players[0];
        WB.park(1, 38, 28); WB.clear(2, 15, 18, 25); PB.items.length = 0;
        WB.place(0, 5, 20); p.cd = 0; p.mdx = 1; p.mdy = 0; p.face = 1;
        const x0 = p.x; if (!PB.useSkill(p)) return null;
        PB.step(Math.ceil(0.6 / dt), dt);
        const rows = [19, 20, 21].map(y => { const xs = []; for (let x = 2; x <= 18; x++) if (PB.full(WB.idx(x, y)) === 1) xs.push(x); return xs; });
        return { dist: (p.x - x0) / PB.board.CELL, rows }; })"""
    fresh("meadow", chars=("elephant", "pig"))
    ref = ev(f"{DASH}(1/60)")
    span = lambda xs: (xs[0], xs[-1]) if xs else None
    gapless = lambda xs: bool(xs) and xs[-1] - xs[0] + 1 == len(xs)
    for name, dt in [("1/10", 1 / 10), ("1/15", 1 / 15), ("1/20", 1 / 20)]:
        fresh("meadow", chars=("elephant", "pig"))
        r = ev(f"{DASH}({dt})")
        ok = all(gapless(xs) and abs(len(xs) - len(rx)) <= 1 and abs(xs[0] - rx[0]) <= 1 for xs, rx in zip(r["rows"], ref["rows"]))
        check(f"[低帧率] dt={name}: 小象冲刺的中间一行和两侧都连续，和 dt=1/60 一样长（±1 格）", ok,
              f"rows 19/20/21 = {[span(xs) for xs in r['rows']]} vs 1/60 {[span(xs) for xs in ref['rows']]}")
        check(f"[低帧率] dt={name}: 冲刺距离和 dt=1/60 相差不到 10%", abs(r["dist"] / ref["dist"] - 1) < .1,
              f"{r['dist']:.2f} vs {ref['dist']:.2f} cells")
    # knock-back: two frozen players start overlapping; how far each is thrown in 1 s of game time
    KNOCK = r"""(dt => { const a = PB.players[0], b = PB.players[1], C = PB.board.CELL;
        WB.clear(2, 15, 18, 25); PB.items.length = 0; WB.park(0, 8, 20); WB.park(1, 9, 20);
        const a0 = a.x, b0 = b.x; PB.step(Math.round(1 / dt), dt);
        return [(a0 - a.x) / C, (b.x - b0) / C]; })"""
    kn = {}
    for name, dt in [("1/60", 1 / 60), ("1/10", 1 / 10)]:
        fresh("meadow", chars=("pig", "elephant")); kn[name] = ev(f"{KNOCK}({dt})")
    ratio = [x / y for x, y in zip(kn["1/10"], kn["1/60"])]
    check("[低帧率] 撞人击退距离: dt=1/10 和 dt=1/60 相差不超过 10%",
          kn["1/60"][0] > 1 and all(abs(q - 1) <= .1 for q in ratio),
          f"1/10 {[round(v, 2) for v in kn['1/10']]} vs 1/60 {[round(v, 2) for v in kn['1/60']]} cells (x{ratio[0]:.3f})")
    # a dashing elephant must hit a rival in its path, head-on or off-centre, not pass through it in one long frame
    TUNNEL = r"""((dt, ox, oy) => { const p = PB.players[0], q = PB.players[1], C = PB.board.CELL;
        WB.clear(2, 15, 18, 25); PB.items.length = 0;
        WB.place(0, 5, 20); p.cd = 0; p.mdx = 1; p.mdy = 0; p.face = 1;
        WB.park(1, 5, 20); q.x += ox * C; q.y += oy * C; q.ox = q.x; q.oy = q.y;
        const qx = q.x, qy = q.y; if (!PB.useSkill(p)) return null; let hit = false;
        for (let f = 0; f < Math.ceil(0.6 / dt); f++) { PB.step(1, dt); if (Math.hypot(q.x - qx, q.y - qy) > .5) hit = true; }
        return hit; })"""
    for name, dt in [("1/10", 1 / 10), ("1/20", 1 / 20)]:
        fresh("meadow", chars=("elephant", "pig"))
        miss = [(ox, oy) for oy in (0, .4, .8, 1.1, 1.3) for ox in (2, 2.3, 2.6, 2.9, 3.2, 3.5, 3.8, 4.1, 4.4, 4.7, 5)
                if not ev(f"{TUNNEL}({dt}, {ox}, {oy})")]
        check(f"[低帧率] dt={name}: 冲刺撞上挡路的对手（正面和偏 0.4～1.3 格，共 55 个位置），不会穿过去", not miss,
              f"passed through at (dx, dy) cells: {miss}" if miss else "55/55 hit")
    # match length: float drift of many small steps may end the match one frame late at most (60 fps already ends on frame 3601)
    LEN = r"""(dt => { let f = 0; while (PB.state === 'play' && f < 5000) { PB.step(1, dt); f++; } return [f, PB.state]; })"""
    lens = {}
    for name, dt in [("1/60", 1 / 60), ("1/10", 1 / 10)]:
        fresh("meadow", chars=("pig", "elephant")); ev("WB.park(0,1,1); WB.park(1,38,28)"); lens[name] = ev(f"{LEN}({dt})")
    check("[低帧率] 一局的帧数: dt=1/60 是 3601 帧（不变），dt=1/10 是 600 或 601 帧（最多多一帧）",
          lens["1/60"] == [3601, "over"] and lens["1/10"][1] == "over" and lens["1/10"][0] in (600, 601), lens)
    inv("低帧率")

    # =============================================================== global invariant, every frame of whole CPU matches
    for st in ["mini", "random"]:
        fresh(st, count=4, mode="pve", chars=("cat", "panda", "rabbit", "chick"))
        ev("(()=>{const p=PB.players[0]; p.ai=Object.assign({}, PB.players[1].ai, {plan:[], lv:2}); for(const q of PB.players) q.ai.lv=2;})()")
        r = ev("""(()=>{ let bad=null, ink=0, skills=0, items=0, lines=0, lk=0, halves=0; const it0=new Set();
            for(let f=0; f<3700 && PB.state==='play'; f++){
              const n0=PB.items.length, l0=PB.lines.length; PB.step(1);
              const v=WB.inv(); if(!v.ok && !bad) bad={frame:f, ...v};
              ink=Math.max(ink,PB.counts[9]); if(PB.players.some(p=>p.cd>5.9)) skills++;
              if(PB.items.length<n0) items++; if(PB.lines.length<l0) lines++;
              if(f%60===0){ let m=0; for(let i=0;i<PB.board.TOTAL;i++) if(PB.half[2*i]!==PB.half[2*i+1]) m++; halves=Math.max(halves,m); }
            }
            for(let i=0;i<PB.board.TOTAL;i++) if(PB.locked[i]) lk++;
            return {bad, state:PB.state, ink, skills, items, lines, lk, halves}; })()""")
        check(f"[不变量] {st} 4 个 CPU 打满 60 秒，每一帧 counts 都和棋盘一致", r["bad"] is None and r["state"] == "over",
              json.dumps(r["bad"]) if r["bad"] else f'ink≤{r["ink"]} items picked={r["items"]} lines done={r["lines"]} locked={r["lk"]} mixed cells≤{r["halves"]}')
        check(f"[不变量] {st} 对局里墨渍、道具、技能、锁定、半格都真的发生了",
              r["ink"] > 0 and r["skills"] > 0 and r["items"] > 0 and r["lk"] > 0 and r["halves"] > 0, r)
        shot(f"soak_{st}")
    check("没有 JS 报错", not errs, errs[:5])
    b.close()
print(f"{sum(res)}/{len(res)} passed" + (f", {len(known)} KNOWN-FAIL" if known else ""))
for k in known: print("  KNOWN-FAIL:", k)
sys.exit(0 if all(res) else 1)
