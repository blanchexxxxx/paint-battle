"""End-to-end test: menus, select screen, every character skill, stages, walls, special tiles, items, languages.
usage: python tests/e2e_test.py <screenshot_dir> [url or -] [chrome|msedge]
(url "-" = the local index.html; pass the GitHub Pages URL to test the live site)"""
import sys, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent   # the repo

OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(exist_ok=True)
URL = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "-" else (ROOT / "index.html").as_uri()
CH = sys.argv[3] if len(sys.argv) > 3 else "chrome"
res = []
def check(name, ok, info=""):
    res.append(bool(ok)); print(("PASS " if ok else "FAIL ") + name, info)

with sync_playwright() as p:
    b = p.chromium.launch(channel=CH, args=["--autoplay-policy=no-user-gesture-required"])
    pg = b.new_context(viewport={"width": 1280, "height": 800}, locale="zh-CN").new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
    pg.goto(URL); pg.wait_for_timeout(600)
    ev = pg.evaluate; kb = pg.keyboard
    W, H = ev("PB.W"), ev("PB.H")
    def pos(x, y):
        r = ev("(()=>{const r=document.getElementById('c').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
        return r[0] + x / W * r[2], r[1] + y / H * r[3]
    def click(x, y): pg.mouse.click(*pos(x, y))
    def ui(name):                                   # click a named control of the current screen
        p = ev(f"PB.ui('{name}')"); assert p, name; click(*p)
    STAGES = ["random", "meadow", "lake", "cross", "stones", "mini", "corridor"]
    def shot(n): pg.screenshot(path=str(OUT / f"{n}.png"))
    def start_match(stage_idx=None, count=None):
        if stage_idx is not None: ui("stage:" + STAGES[stage_idx])
        if count is not None: ui(f"count:{count}")
        pg.wait_for_timeout(100)

    # ---------- select screen
    kb.press("Space"); pg.wait_for_timeout(200)
    check("2P select", ev("PB.state") == "select" and ev("PB.sel.count") == 2)
    kb.press("KeyD")
    check("P1 skips P2's character (unique chars)", ev("PB.sel.slots[0].ch") == "rabbit", ev("PB.sel.slots[0].ch"))
    kb.press("ArrowLeft")
    check("P2 switches", ev("PB.sel.slots[1].ch") == "pig", ev("PB.sel.slots[1].ch"))
    shot("select2")
    kb.press("Tab"); kb.press("Tab"); pg.wait_for_timeout(150)
    check("Tab -> 4 players", ev("PB.sel.count") == 4)
    chars = ev("PB.sel.slots.slice(0,4).map(s=>s.ch)")
    check("4 distinct characters", len(set(chars)) == 4, chars)
    kb.press("Digit3")
    start_match(stage_idx=2)
    check("stage pill -> lake", ev("PB.sel.stage") == "lake")
    shot("select4")
    kb.press("KeyW"); kb.press("ArrowUp"); pg.wait_for_timeout(1100)
    check("countdown with 4 players", ev("PB.state") == "count" and len(ev("PB.players")) == 4)
    shot("count_lake")
    pg.wait_for_timeout(3100)
    bd = ev("PB.board")
    check("lake stage has a hole", bd["stage"] == "lake" and bd["PLAY"] < 1200, bd)
    check("2 CPUs in 4P pvp", ev("PB.players.map(p=>!!p.ai).join()") == "false,false,true,true")
    pg.wait_for_timeout(6000)
    shot("play_lake4")
    cpu = ev("PB.counts[3]+PB.counts[4]")
    check("CPUs paint on lake", cpu > 40, cpu)
    # nobody inside the lake
    inside = ev("PB.players.some(p=>{const b=PB.board;const cx=Math.floor((p.x-b.BX)/b.CELL),cy=Math.floor((p.y-b.BY)/b.CELL);return PB.half[2*(cy*b.COLS+cx)]===255})")
    check("no player inside a hole", not inside)
    kb.press("Escape")

    # ---------- each stage builds & renders
    for i, st in enumerate(["random", "meadow", "lake", "cross", "stones", "mini", "corridor"]):
        kb.press("Space") if ev("PB.state") == "menu" else None
        pg.wait_for_timeout(100)
        if ev("PB.state") != "select":
            kb.press("Escape"); kb.press("Space"); pg.wait_for_timeout(100)
        start_match(stage_idx=i)
        kb.press("KeyW"); kb.press("ArrowUp"); pg.wait_for_timeout(4300)
        bd = ev("PB.board")
        ok = ev("PB.state") == "play" and bd["PLAY"] > 300 and bd["BW"] <= 800 and bd["BH"] <= 600
        check(f"stage {st} playable", ok, f'{bd["stage"]} {bd["COLS"]}x{bd["ROWS"]} cell={bd["CELL"]} play={bd["PLAY"]}')
        sp = ev("PB.players.every(p=>{const b=PB.board;const cx=Math.floor((p.x-b.BX)/b.CELL),cy=Math.floor((p.y-b.BY)/b.CELL);return PB.half[2*(cy*b.COLS+cx)]!==255})")
        check(f"stage {st} spawns on floor", sp)
        specials = ev("[PB.hard.reduce((a,b)=>a+b,0), PB.lockTile.reduce((a,b)=>a+b,0), PB.lines.length]")
        check(f"stage {st} has specials", specials[0] > 0 and specials[1] > 0 and specials[2] >= 1, specials)
        pg.wait_for_timeout(1500)
        shot(f"stage_{st}")
        kb.press("Escape"); pg.wait_for_timeout(80); kb.press("Space"); pg.wait_for_timeout(150)

    # ---------- skills on meadow, 2 players, others parked
    ui("count:2")
    start_match(stage_idx=1)
    kb.press("KeyW"); kb.press("ArrowUp"); pg.wait_for_timeout(4300)
    check("meadow 2P play", ev("PB.state") == "play" and ev("PB.board.stage") == "meadow")
    SETUP = """((ch, cx, cy)=>{ const b=PB.board, p=PB.players[0], o=PB.players[1];
        o.x=b.BX+38.5*b.CELL; o.y=b.BY+28.5*b.CELL; o.frozenT=999;
        p.ch=ch; p.cd=0; p.x=b.BX+(cx+.5)*b.CELL; p.y=b.BY+(cy+.5)*b.CELL; p.kx=p.ky=0; p.mdx=1; p.mdy=0; p.face=1; p.frozenT=0;
        for (let i=0;i<b.TOTAL;i++){ PB.hard[i]=0; PB.lockTile[i]=0; }
        PB.lines.length=0; PB.items.length=0; })"""
    OWN = "((x0,y0,x1,y1)=>{let n=0;const b=PB.board;for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++)n+=PB.full(y*b.COLS+x)===1;return n})"
    MIX = "((x0,y0,x1,y1)=>{let n=0;const b=PB.board;for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){const i=y*b.COLS+x;n+=PB.half[2*i]!==PB.half[2*i+1]&&(PB.half[2*i]===1||PB.half[2*i+1]===1)};return n})"
    def skill(ch, cx, cy, wait=450):
        ev(f"{SETUP}('{ch}',{cx},{cy})"); pg.wait_for_timeout(60)
        ok = ev("PB.useSkill(PB.players[0])")
        pg.wait_for_timeout(wait)
        return ok
    check("pig skill used", skill("pig", 8, 8))
    n = ev(f"{OWN}(5,5,11,11)"); check("pig: round blob ≈21 cells", n >= 21, n)
    shot("skill_pig")
    skill("elephant", 5, 20, 600)
    n = ev(f"{OWN}(4,19,14,21)"); x = ev("Math.floor((PB.players[0].x-PB.board.BX)/PB.board.CELL)")
    check("elephant: dashed ~7 cells", x >= 11, x); check("elephant: 3-wide stripe", n >= 18, n)
    skill("rabbit", 20, 6, 700)
    x = ev("Math.floor((PB.players[0].x-PB.board.BX)/PB.board.CELL)")
    n = ev(f"{OWN}(20,0,30,12)")
    check("rabbit: hopped ~5 cells", x >= 24, x); check("rabbit: giant tetromino (16 cells)", n >= 16, n)
    shot("skill_rabbit")
    skill("chick", 30, 15, 300)
    check("chick: egg placed", ev("PB.eggs.length") == 1)
    ev("PB.players[0].x += 0")
    pg.wait_for_timeout(1300)
    n = ev(f"{OWN}(27,12,33,18)"); check("chick: + flower after hatch (17 cells)", n >= 17, n)
    skill("penguin", 10, 26, 100)
    check("penguin: skating", ev("PB.players[0].slideT") > 1.7)
    kb.down("KeyD"); ev("PB.step(36)"); kb.up("KeyD")             # 0.6 s of game time, independent of the real frame rate
    n = ev(f"{OWN}(8,25,30,27)"); check("penguin: 3-wide trail", n >= 18, n)
    skill("panda", 30, 24, 200)
    lk = ev("(()=>{let n=0;const b=PB.board;for(let y=23;y<=25;y++)for(let x=29;x<=31;x++)n+=PB.locked[y*b.COLS+x]===1;return n})()")
    check("panda: 5 locked cells", lk == 5, lk)
    rv = ev("PB.paintCell(30,24,2,{force:true})")
    check("locked cell can't be repainted by rival", rv is False)
    skill("cat", 18, 17, 500)
    m = ev(f"{MIX}(10,10,28,26)"); n = ev(f"{OWN}(10,10,28,26)")
    check("cat: half-cell triangles", m >= 15, m); check("cat: diagonal full cells", n >= 11, n)
    shot("skill_cat")
    ev(f"{SETUP}('bear',35,5)"); ev("PB.players[1].frozenT=0; PB.players[1].x=PB.board.BX+37.5*PB.board.CELL; PB.players[1].y=PB.board.BY+4.5*PB.board.CELL")
    ev("PB.useSkill(PB.players[0])"); pg.wait_for_timeout(200)
    n = ev(f"{OWN}(33,3,36,6)"); check("bear: 4x4 block", n >= 16, n)
    check("bear: slows nearby rival", ev("PB.players[1].slowT") > 1)
    check("skill cooldown set", ev("PB.players[0].cd") > 5)
    check("skill blocked while cooling", ev("PB.useSkill(PB.players[0])") is False)
    # key E triggers P1 skill
    ev(f"{SETUP}('pig',20,22)")
    kb.press("KeyE"); pg.wait_for_timeout(300)
    check("E key uses P1 skill", ev("PB.players[0].cd") > 5)
    ev("PB.players[1].frozenT=0; PB.players[1].cd=0")
    kb.press("Enter"); pg.wait_for_timeout(200)
    check("Enter uses P2 skill", ev("PB.players[1].cd") > 3)

    # ---------- special tiles
    r = ev("""(()=>{ const b=PB.board, i=12*b.COLS+4; PB.hard[i]=1;
        const a=PB.paintCell(4,12,1,{hit:true}); const c=PB.paintCell(4,12,1,{hit:true}); return [a,c,PB.full(i)]; })()""")
    check("hard tile needs two passes", r == [False, True, 1], r)
    r = ev("""(()=>{ const b=PB.board, i=2*b.COLS+20; PB.lockTile[i]=1;
        PB.paintCell(20,2,2); const lockedTo=PB.locked[i]; const again=PB.paintCell(20,2,1,{force:true}); return [lockedTo,again]; })()""")
    check("lock tile locks to first painter", r == [2, False], r)
    r = ev("""(()=>{ const b=PB.board; PB.lines.length=0; PB.lines.push({cells:[5*b.COLS+30,5*b.COLS+31,5*b.COLS+32,5*b.COLS+33,5*b.COLS+34,5*b.COLS+35],born:0});
        for(let x=30;x<=35;x++) PB.paintCell(x,5,1); PB.checkLines();
        let lk=0; for(let x=30;x<=35;x++) lk+=PB.locked[5*b.COLS+x]===1; return [PB.lines.length, lk, PB.full(4*b.COLS+32)]; })()""")
    check("bonus line completes: locked + band painted", r[0] == 0 and r[1] == 6 and r[2] == 1, r)
    ink0 = ev("PB.counts[9]"); ev("PB.spawnInk(); PB.spawnInk(); PB.spawnInk()")   # 3 splats: one alone may land on old ink
    check("grey ink splat", ev("PB.counts[9]") > ink0 + 10, ev("PB.counts[9]"))
    pg.wait_for_timeout(300); shot("specials")
    # items
    ev("""(()=>{const b=PB.board,p=PB.players[0]; p.x=b.BX+20.5*b.CELL; p.y=b.BY+15.5*b.CELL; PB.items.length=0; PB.spawnItem('slow',20,15);})()""")
    pg.wait_for_timeout(150); check("slow item slows rival", ev("PB.players[1].slowT") > 2)
    ev("""(()=>{const b=PB.board,p=PB.players[0]; p.x=b.BX+20.5*b.CELL; p.y=b.BY+15.5*b.CELL; PB.items.length=0; PB.spawnItem('brush',20,15);})()""")
    pg.wait_for_timeout(150); check("brush item", ev("PB.players[0].brushT") > 3)
    check("counts consistent", ev("(()=>{let s=0;for(const c of PB.counts)s+=c;return s===2*PB.board.PLAY})()"))
    # ---------- end + ranking
    ev("PB.timeLeft=0.2"); pg.wait_for_timeout(1500)
    check("game over", ev("PB.state") == "over"); shot("over2")
    kb.press("Escape")
    # ---------- select screen: roster strip + active card
    kb.press("Space"); pg.wait_for_timeout(150); ui("count:2"); pg.wait_for_timeout(60)
    ui("pick:panda"); pg.wait_for_timeout(60)
    check("roster click sets P1", ev("PB.sel.slots[0].ch") == "panda", ev("PB.sel.slots[0].ch"))
    ui("card:1"); pg.wait_for_timeout(60); ui("pick:cat"); pg.wait_for_timeout(60)
    check("roster click sets the active card (P2)", ev("PB.sel.slots[1].ch") == "cat" and ev("PB.sel.slots[0].ch") == "panda")
    ui("pick:panda"); pg.wait_for_timeout(60)
    check("taken character cannot be picked twice", ev("PB.sel.slots[1].ch") == "cat")
    ui("arrow:0:1"); pg.wait_for_timeout(60)
    check("arrow button cycles", ev("PB.sel.slots[0].ch") != "panda")
    # ---------- walls
    ev("PB.sel.slots[0].ch='rabbit'; PB.sel.slots[1].ch='pig'")
    start_match(stage_idx=6)
    kb.press("KeyW"); kb.press("ArrowUp"); ev("PB.step(60)"); ev("PB.step(200)")
    w = ev("(()=>{const b=PB.board,w=PB.wall;let n=0,hi=0,bad=0;for(let i=0;i<b.TOTAL;i++){if(w[i]){n++;if(w[i]===2)hi++;if(PB.half[2*i]!==255)bad++;}}return [n,hi,bad]})()")
    check("corridor: high walls, all blocked cells", w[0] > 40 and w[0] == w[1] and w[2] == 0, w)
    hop = """(kind)=>{ const b=PB.board, P=PB.players[0], w=PB.wall; for(let i=0;i<b.TOTAL;i++) if(w[i]) w[i]=kind;
        P.x=b.BX+3.5*b.CELL; P.y=b.BY+5.5*b.CELL; P.mdx=1; P.mdy=0; P.cd=0; P.frozenT=0; P.hop=null; PB.useSkill(P); PB.step(40);
        return Math.floor((P.x-b.BX)/b.CELL); }"""
    x_low = ev(f"({hop})(1)"); x_high = ev(f"({hop})(2)")
    check("rabbit hops over a low wall", x_low >= 7, x_low); check("a high wall stops the hop", x_high == 4, x_high)
    kb.press("Escape")
    kb.press("Space"); pg.wait_for_timeout(100); start_match(stage_idx=4)
    kb.press("KeyW"); kb.press("ArrowUp"); ev("PB.step(60)"); ev("PB.step(200)")
    w = ev("(()=>{const w=PB.wall;let lo=0,hi=0,rk=0;for(const v of w){if(v===1)lo++;if(v===2)hi++;if(v===3)rk++;}return [lo,hi,rk,PB.rocks.length,PB.hedges.length]})()")
    check("stones: 12 hedge blocks (low) and 12 rocks (high), fixed design", w == [48, 0, 48, 12, 12], w)
    sym = ev("(()=>{const b=PB.board,w=PB.wall;for(let y=0;y<b.ROWS;y++)for(let x=0;x<b.COLS;x++){const v=w[y*b.COLS+x];if(v!==w[y*b.COLS+b.COLS-1-x]||v!==w[(b.ROWS-1-y)*b.COLS+x])return false;}return true})()")
    check("stones: mirrored into all four quarters", sym)
    rhop = """(cx,cy)=>{ const b=PB.board, P=PB.players[0]; P.ch='rabbit';
        P.x=b.BX+(cx+.5)*b.CELL; P.y=b.BY+(cy+.5)*b.CELL; P.mdx=1; P.mdy=0; P.cd=0; P.frozenT=0; P.hop=null; PB.useSkill(P); PB.step(40);
        return Math.floor((P.x-b.BX)/b.CELL); }"""
    x_hedge = ev(f"({rhop})(6,8)"); x_rock = ev(f"({rhop})(10,14)")
    check("rabbit hops over a hedge", x_hedge >= 10, x_hedge); check("a rock stops the hop", x_rock == 13, x_rock)
    h = ev("(()=>{const b=PB.board,h=PB.hard;let odd=0,n=0;for(let y=0;y<b.ROWS;y+=2)for(let x=0;x<b.COLS;x+=2){const q=[h[y*b.COLS+x],h[y*b.COLS+x+1],h[(y+1)*b.COLS+x],h[(y+1)*b.COLS+x+1]].filter(v=>v===1).length; if(q===4)n++; else if(q) odd++;}return [n,odd]})()")
    check("hard floor comes in whole 2x2 tiles", h[0] > 0 and h[1] == 0, h)
    kb.press("Escape")
    # ---------- every blocked cell has a look (water or a drawn wall), rocks are whole 2x2 pictures, floor is connected
    LOOK = """(key)=>{ PB.buildStage(key); const b=PB.board, C=b.COLS, R=b.ROWS, N=b.TOTAL, h=PB.half, w=PB.wall, V=255, bad=[];
        const blocked=i=>h[2*i]===V, cover=new Uint8Array(N);
        for(const r of PB.rocks){ const x=r%C, y=(r/C)|0; if(x%2||y%2) bad.push('rock off the 2x2 grid '+x+','+y);
          for(const [dx,dy] of [[0,0],[1,0],[0,1],[1,1]]){ const i=(y+dy)*C+x+dx;
            if(x+dx>=C||y+dy>=R||w[i]!==3||!blocked(i)) bad.push('rock '+x+','+y+' is not whole'); else cover[i]++; } }
        const hset=new Set(PB.hedges);                       // hedges: whole 2x2 blocks, straight runs or L corners
        for(const r of PB.hedges){ const x=r%C, y=(r/C)|0; if(x%2||y%2) bad.push('hedge off the 2x2 grid '+x+','+y);
          for(const [dx,dy] of [[0,0],[1,0],[0,1],[1,1]]){ const i=(y+dy)*C+x+dx;
            if(x+dx>=C||y+dy>=R||w[i]!==1||!blocked(i)) bad.push('hedge '+x+','+y+' is not whole'); else cover[i]++; }
          const nh=(x>=2&&hset.has(r-2))+(hset.has(r+2)&&x+2<C), nv=hset.has(r-2*C)+hset.has(r+2*C);
          if(nh&&nv&&(nh>1||nv>1)) bad.push('hedge junction without a picture '+x+','+y); }
        let water=0, hedge=0, brick=0;
        for(let i=0;i<N;i++){ if(!blocked(i)){ if(w[i]) bad.push('wall look on a floor cell '+i); continue; }
          if((w[i]===3||w[i]===1)&&cover[i]!==1) bad.push('hedge/rock cell without its picture '+i); if(w[i]>3) bad.push('unknown wall '+w[i]);
          if(!w[i]) water++; if(w[i]===1) hedge++; if(w[i]===2) brick++; }
        const seen=new Uint8Array(N), small=[];             // water: no stray puddles (each pool >= 6 cells)
        for(let s=0;s<N;s++){ if(seen[s]||!blocked(s)||w[s]) continue; let n=0; const st=[s]; seen[s]=1;
          while(st.length){ const i=st.pop(), x=i%C; n++; for(const j of [x>0?i-1:-1, x<C-1?i+1:-1, i-C, i+C])
            if(j>=0&&j<N&&!seen[j]&&blocked(j)&&!w[j]){ seen[j]=1; st.push(j); } }
          if(n<6) small.push(n); }
        if(small.length) bad.push('stray water '+small.join('/'));
        let first=-1, floor=0; for(let i=0;i<N;i++) if(!blocked(i)){ floor++; if(first<0) first=i; }
        const vis=new Uint8Array(N), st=[first]; vis[first]=1; let reach=0;
        while(st.length){ const i=st.pop(), x=i%C; reach++; for(const j of [x>0?i-1:-1, x<C-1?i+1:-1, i-C, i+C])
          if(j>=0&&j<N&&!vis[j]&&!blocked(j)){ vis[j]=1; st.push(j); } }
        if(reach!==floor||floor!==b.PLAY) bad.push('floor not connected '+reach+'/'+floor+'/'+b.PLAY);
        const sol=(x,y)=>x<0||y<0||x>=C||y>=R||blocked(y*C+x);
        for(let i=0;i<N;i++){ const x=i%C,y=(i/C)|0; if(!blocked(i)&&((sol(x-1,y)&&sol(x+1,y))||(sol(x,y-1)&&sol(x,y+1)))) { bad.push('1-cell slot '+x+','+y); break; } }
        return {bad:bad.slice(0,4), water, hedge, brick, rocks:PB.rocks.length, hedges:PB.hedges.length, fix:PB.stageFix}; }"""
    kb.press("Escape"); pg.wait_for_timeout(100); kb.press("Space"); pg.wait_for_timeout(150)
    for st in ["meadow", "lake", "cross", "stones", "mini", "corridor"]:
        r = ev(f"({LOOK})('{st}')")
        ok = not r["bad"] and (r["water"] > 0) == (st in ("lake", "cross"))
        check(f"stage {st}: every blocked cell has a look, hedges and rocks whole, floor connected", ok, r)
    runs = [ev(f"({LOOK})('random')") for _ in range(60)]
    badruns = [r for r in runs if r["bad"]]
    check("random x60: every blocked cell has a look, hedges and rocks whole, floor connected", not badruns, badruns[:2])
    tot = [sum(r[k] > 0 for r in runs) for k in ("hedge", "brick", "rocks", "water")]
    check("random x60: hedges, brick walls, rocks and ponds all show up", tot[0] > 40 and tot[1] > 10 and tot[2] > 40 and tot[3] > 10,
          f"layouts with hedge/brick/rock/pond = {tot}, max re-rolls = {max(r['fix']['tries'] for r in runs)}")
    kb.press("Escape")
    # ---------- vs CPU with 4 players: ranking
    kb.press("ArrowDown"); kb.press("Enter"); pg.wait_for_timeout(150)
    check("vs CPU select", ev("PB.mode") == "pve")
    ui("count:4"); pg.wait_for_timeout(100)
    shot("select_cpu4")
    kb.press("KeyW"); pg.wait_for_timeout(4300)
    check("vs CPU 4 players", ev("PB.players.filter(p=>p.ai).length") == 3)
    pg.wait_for_timeout(8000); shot("play_cpu4")
    ev("PB.timeLeft=0.2"); pg.wait_for_timeout(1500); shot("over4")
    check("4P over", ev("PB.state") == "over")
    kb.press("Space"); pg.wait_for_timeout(200)
    check("rematch", ev("PB.state") == "count")
    # ---------- languages render
    for lg in ["ja", "en"]:
        kb.press("Escape"); ev(f"PB.settings.lang='{lg}'"); kb.press("Space"); pg.wait_for_timeout(150)
        ui("count:4"); pg.wait_for_timeout(200); shot(f"select4_{lg}")
    check("no JS errors", not errs, errs[:5])
    b.close()
print(f"{sum(res)}/{len(res)} passed")
