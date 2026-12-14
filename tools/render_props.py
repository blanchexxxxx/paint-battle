"""Render the board props (Kenney "Platformer Kit", CC0) to PNG textures with three.js in headless Chrome.
usage: python render_props.py "<Platformer Kit>/Models/GLB format" <out_dir> [name ...]
(give names to re-render only those entries, so unrelated textures do not change)
top  = orthographic view straight down (floor / wall-top textures)
front = orthographic view from the front (front faces of the slab and the walls)
iso  = the board camera (lock / star markers, rocks)
hedge pieces = 2x2-cell hedge blocks in the game's own projection (see renderPiece), one PNG per neighbour pattern"""
import base64, pathlib, sys
from playwright.sync_api import sync_playwright
GLB = pathlib.Path(sys.argv[1]); OUT = pathlib.Path(sys.argv[2]); OUT.mkdir(exist_ok=True); ONLY = set(sys.argv[3:])
PAGE = """<!doctype html><html><body style="margin:0;background:transparent">
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",
"three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>
<script type="module">
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setClearColor(0x000000, 0); renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);
const loader = new GLTFLoader();
// o: {yaw, pitch, px (pixels per model unit), fit (true = auto), size}
window.renderModel = async (b64, base, o) => {
  const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0)).buffer;
  const gltf = await new Promise((res, rej) => loader.parse(bin, base, res, rej));
  const scene = new THREE.Scene(), root = gltf.scene;
  const box = new THREE.Box3().setFromObject(root), c = box.getCenter(new THREE.Vector3()), s = box.getSize(new THREE.Vector3());
  root.position.set(-c.x, -c.y, -c.z);
  const pivot = new THREE.Group(); pivot.add(root); scene.add(pivot); pivot.rotation.y = (o.yaw || 0) * Math.PI / 180;
  scene.add(new THREE.HemisphereLight(0xffffff, 0xe2dcee, o.flat ? 2.6 : 1.72));
  if (!o.flat) {
    const key = new THREE.DirectionalLight(0xfff4e4, 1.55); key.position.set(-2.0, 4.6, 3.4); scene.add(key);
    const rim = new THREE.DirectionalLight(0xe6eeff, .45); rim.position.set(3, 2, -3); scene.add(rim);
  }
  const p = (o.pitch || 0) * Math.PI / 180;
  let w, h;
  if (o.px) { w = o.w; h = o.h; } else { const r = Math.max(s.x, s.y, s.z) * 1.6; w = h = r; }
  const cam = new THREE.OrthographicCamera(-w / 2, w / 2, h / 2, -h / 2, .01, 100);
  cam.position.set(0, Math.sin(p) * 10, Math.cos(p) * 10); if (o.pitch >= 89.9) cam.up.set(0, 0, -1); cam.lookAt(0, 0, 0);
  const W = o.px ? Math.round(w * o.px) : o.size, H = o.px ? Math.round(h * o.px) : o.size;
  renderer.setPixelRatio(1); renderer.setSize(W, H); renderer.render(scene, cam);
  return { url: renderer.domElement.toDataURL("image/png"), size: [s.x, s.y, s.z], min: [box.min.x, box.min.y, box.min.z] };
};
// One 2x2-cell hedge block (a cell = 0.15 model units, a block = 0.3 = the hedge's thickness), drawn in the game's
// own oblique projection so that blocks tile exactly: camera straight down, and every point is moved back by
// f * height, so tops keep their true size and front faces show f * their height (normals stay real: real lighting).
// o: {kind: "straight" | "corner", conns: neighbour blocks among "NESW", vertical, yaw (corner), f, px, w, h, eps}
// Straight blocks: the hedge is stretched between its two bevelled ends (its vertices sit only at x = ±0.5 / ±0.45),
// ending inside the block on an open side and running on past a connected side, where it is clipped at the block
// edge + eps (0.2 cell: the antialiased cut edges of two neighbours then lie over each other's solid part, so no floor shows through).
window.renderPiece = async (b64, base, o) => {
  const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0)).buffer;
  const gltf = await new Promise((res, rej) => loader.parse(bin, base, res, rej));
  const scene = new THREE.Scene(), root = gltf.scene; root.updateMatrixWorld(true);
  scene.add(new THREE.HemisphereLight(0xffffff, 0xe2dcee, 1.72));
  const key = new THREE.DirectionalLight(0xfff4e4, 1.55); key.position.set(-2.0, 4.6, 3.4); scene.add(key);
  const rim = new THREE.DirectionalLight(0xe6eeff, .45); rim.position.set(3, 2, -3); scene.add(rim);
  const B = .15, far = 2, e = o.eps, f = o.f, has = d => o.conns.includes(d);
  const yaw = (o.yaw || 0) * Math.PI / 180, cs = Math.cos(yaw), sn = Math.sin(yaw);
  const plane = (nx, ny, nz, c) => { const n = new THREE.Vector3(nx, ny, nz), l = n.length(); return new THREE.Plane(n.divideScalar(l), c / l); };
  const planes = [];                                  // keep the block (real z = z' + f*y)
  if (has("E")) planes.push(plane(-1, 0, 0, B + e)); if (has("W")) planes.push(plane(1, 0, 0, B + e));
  if (has("S")) planes.push(plane(0, -f, -1, B + e)); if (has("N")) planes.push(plane(0, f, 1, B + e));
  const xa = o.vertical ? (has("S") ? -far : -B) : (has("W") ? -far : -B), xb = o.vertical ? (has("N") ? far : B) : (has("E") ? far : B);
  root.traverse(m => {
    if (!m.isMesh) return;
    const g = m.geometry.clone(); g.applyMatrix4(m.matrixWorld);
    const p = g.attributes.position, n = g.attributes.normal;
    for (let i = 0; i < p.count; i++) {
      let x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      if (o.kind === "corner") { x += .35; z -= .35; }          // the corner square of the L to the block centre
      else { z -= .35; x = x < 0 ? xa + (x + .5) : xb - (.5 - x); }
      const rx = x * cs + z * sn, rz = -x * sn + z * cs;          // turn about y (+90: east -> north)
      p.setXYZ(i, rx, y, rz - f * y);
      if (n) { const nx = n.getX(i), nz = n.getZ(i); n.setXYZ(i, nx * cs + nz * sn, n.getY(i), -nx * sn + nz * cs); }
    }
    g.computeBoundingBox(); g.computeBoundingSphere();
    const mats = (Array.isArray(m.material) ? m.material : [m.material]).map(mt => { const c = mt.clone(); c.clippingPlanes = planes; return c; });
    scene.add(new THREE.Mesh(g, Array.isArray(m.material) ? mats : mats[0]));
  });
  const cam = new THREE.OrthographicCamera(-o.w / 2, o.w / 2, o.h / 2, -o.h / 2, .01, 100);
  cam.position.set(0, 10, 0); cam.up.set(0, 0, -1); cam.lookAt(0, 0, 0);
  renderer.localClippingEnabled = true;
  renderer.setPixelRatio(1); renderer.setSize(Math.round(o.w * o.px), Math.round(o.h * o.px)); renderer.render(scene, cam);
  renderer.localClippingEnabled = false;
  return { url: renderer.domElement.toDataURL("image/png") };
};
window.ready = true;
</script></body></html>"""
# name: (model, view options)   px = pixels per model unit, w/h = framed size in model units
SPECS = {
  "floor_top":   ("block-snow-low", dict(pitch=90, px=256, w=1.0, h=1.0)),
  "floor_front": ("block-snow-low", dict(pitch=0, px=256, w=1.0, h=0.5)),
  "brick_top":   ("brick", dict(pitch=90, px=512, w=0.5, h=0.5)),
  "brick_front": ("brick", dict(pitch=0, px=512, w=0.5, h=0.5)),
  "planks_top":  ("platform", dict(pitch=90, px=256, w=1.0, h=1.0)),
  "lock_iso":    ("lock", dict(yaw=-24, pitch=30, px=640, w=0.5, h=0.5)),
  "star_iso":    ("star", dict(yaw=-20, pitch=24, px=640, w=0.5, h=0.5)),
  # rock pile (0.65 x 0.4 x 0.66) seen by the board camera; one rock = 2x2 cells
  "rocks_iso":   ("rocks", dict(yaw=-18, pitch=38, px=640, w=1.0, h=1.0)),
}
# low wall = hedge, one 2x2-cell block per neighbour pattern. f = 0.27: the 0.4-high hedge shows a 0.108-unit
# (0.72-cell, about PR*0.95) front face. Frame: x ±0.21, z' ±0.3 around the block's ground centre (= image centre).
PIECE = dict(f=.27, px=300, w=.42, h=.6, eps=.03)   # 300 px per unit = 45 px per cell (HEDGE_PX)
HEDGE_PIECES = {   # name: (model, kind, connected sides, vertical, yaw)
  "hS": ("hedge", "straight", "", False, 0), "hL": ("hedge", "straight", "E", False, 0),
  "hM": ("hedge", "straight", "EW", False, 0), "hR": ("hedge", "straight", "W", False, 0),
  "vT": ("hedge", "straight", "S", True, 90), "vM": ("hedge", "straight", "NS", True, 90), "vB": ("hedge", "straight", "N", True, 90),
  "cNE": ("hedge-corner", "corner", "NE", False, 0), "cNW": ("hedge-corner", "corner", "NW", False, 90),
  "cWS": ("hedge-corner", "corner", "WS", False, 180), "cES": ("hedge-corner", "corner", "ES", False, 270),
}
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    pg = b.new_page(viewport={"width": 700, "height": 700}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.route("https://local.test/", lambda r: r.fulfill(body=PAGE, content_type="text/html"))
    pg.route("**/Textures/*", lambda r: r.fulfill(body=next(GLB.rglob(r.request.url.split("/")[-1])).read_bytes(), content_type="image/png", headers={"Access-Control-Allow-Origin": "*"}))
    pg.goto("https://local.test/"); pg.wait_for_function("window.ready === true", timeout=60000)
    for name, (model, o) in SPECS.items():
        if ONLY and name not in ONLY: continue
        r = pg.evaluate("([b,base,o]) => window.renderModel(b,base,o)", [base64.b64encode((GLB / f"{model}.glb").read_bytes()).decode(), "https://local.test/", o])
        (OUT / f"{name}.png").write_bytes(base64.b64decode(r["url"].split(",")[1]))
        print(name, [round(x, 2) for x in r["size"]])
    if not ONLY or "hedge_pieces" in ONLY:
        for k, (model, kind, conns, vertical, yaw) in HEDGE_PIECES.items():
            o = dict(PIECE, kind=kind, conns=conns, vertical=vertical, yaw=yaw)
            r = pg.evaluate("([b,base,o]) => window.renderPiece(b,base,o)", [base64.b64encode((GLB / f"{model}.glb").read_bytes()).decode(), "https://local.test/", o])
            (OUT / f"hedge_{k}.png").write_bytes(base64.b64decode(r["url"].split(",")[1]))
            print("hedge", k)
    if errs: print("ERRORS", errs[:3])
    b.close()
