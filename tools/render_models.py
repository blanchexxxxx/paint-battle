"""Render Kenney "Cube Pets" (CC0) GLB models to transparent PNGs with three.js in headless Chrome.
usage: python render3d.py <glb_dir> <out_dir> [names...]
Each model is rendered in several fixed views (portrait / in-game front / in-game back)."""
import base64, json, pathlib, sys
from playwright.sync_api import sync_playwright

GLB = pathlib.Path(sys.argv[1]); OUT = pathlib.Path(sys.argv[2]); OUT.mkdir(exist_ok=True)
NAMES = sys.argv[3:] or [f.stem.replace("animal-", "") for f in sorted(GLB.glob("*.glb"))]
# view: (yaw°, pitch°, size px)   yaw 0 = model facing the camera
# view: (yaw°, pitch°, size px, half-extent in model units, look-at height)
VIEWS = {"hero": (-26, 13, 720, 1.5, .95), "front": (-22, 36, 512, 1.4, .72), "back": (158, 36, 512, 1.4, .72)}

PAGE = """<!doctype html><html><body style="margin:0;background:transparent">
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",
"three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>
<script type="module">
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setClearColor(0x000000, 0);
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);
const loader = new GLTFLoader();
window.renderModel = async (b64, yaw, pitch, size, r, cy) => {
  const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0)).buffer;
  const gltf = await new Promise((res, rej) => loader.parse(bin, "https://local.test/", res, rej));
  const scene = new THREE.Scene();
  const root = gltf.scene; scene.add(root);
  root.traverse(o => { if (o.isMesh && o.material && o.material.map) { o.material.map.anisotropy = 8; } });
  const box = new THREE.Box3().setFromObject(root), c = box.getCenter(new THREE.Vector3()), s = box.getSize(new THREE.Vector3());
  root.position.set(-c.x, -box.min.y, -c.z);
  const pivot = new THREE.Group(); scene.remove(root); pivot.add(root); scene.add(pivot);
  pivot.rotation.y = yaw * Math.PI / 180;
  scene.add(new THREE.HemisphereLight(0xffffff, 0xe2dcee, 1.72));
  const key = new THREE.DirectionalLight(0xfff4e4, 1.55); key.position.set(-2.0, 4.6, 3.4); scene.add(key);
  const rim = new THREE.DirectionalLight(0xe6eeff, .45); rim.position.set(3, 2, -3); scene.add(rim);
  const cam = new THREE.OrthographicCamera(-r, r, r, -r, .01, 100);
  const p = pitch * Math.PI / 180;
  cam.position.set(0, cy + Math.sin(p) * 10, Math.cos(p) * 10); cam.lookAt(0, cy, 0);
  renderer.setPixelRatio(1); renderer.setSize(size, size);
  renderer.render(scene, cam);
  return { url: renderer.domElement.toDataURL("image/png"), size: [s.x, s.y, s.z] };
};
window.ready = true;
</script></body></html>"""

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    pg = b.new_page(viewport={"width": 700, "height": 700})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
    pg.route("https://local.test/", lambda r: r.fulfill(body=PAGE, content_type="text/html"))
    TEX = next(GLB.parent.rglob("colormap.png")).read_bytes()
    pg.route("**/Textures/colormap.png", lambda r: r.fulfill(body=TEX, content_type="image/png", headers={"Access-Control-Allow-Origin": "*"}))
    pg.goto("https://local.test/")
    pg.wait_for_function("window.ready === true", timeout=60000)
    for n in NAMES:
        b64 = base64.b64encode((GLB / f"animal-{n}.glb").read_bytes()).decode()
        for v, (yaw, pitch, size, rr_, cy) in VIEWS.items():
            r = pg.evaluate("([b,y,p,s,r,c]) => window.renderModel(b,y,p,s,r,c)", [b64, yaw, pitch, size, rr_, cy])
            (OUT / f"{n}_{v}.png").write_bytes(base64.b64decode(r["url"].split(",")[1]))
        print(n, [round(x, 2) for x in r["size"]])
    if errs: print("ERRORS", errs[:5])
    b.close()
