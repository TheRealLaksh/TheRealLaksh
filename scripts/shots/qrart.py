"""QR Art card, reshot 3 Dec 2026 and again 6 Dec 2026 (shot list format: see the top of scripts/screens.py). The story needs real typing, a real
drop and a slider moved frame by frame, so this card films itself with film(page): 85 frames, 7.1 s, every frame the live site at
https://qrart.lakshpradhwani.com doing the real thing.

  poster   the finished code: a picture blended into a QR code (style Soft), the six style chips beside it
  start    "Remove picture" (a plain code, an empty drop zone), the page scrolls up to step 1, the link text is selected
  step 1   the link is typed 1-2 keys per frame and the code is redrawn on every key
  step 2   a picture is dragged over the page (the site's own "Drop your picture to use it" overlay) and dropped, the camera
           pushes in under the overlay, then "Picture strength" goes 0 -> 78 and the picture blends into the code
  step 3   the page scrolls to the chips and the camera pulls back; six real clicks: Bold, Mono, Ocean, Sunset, Forest, Soft.
           The camera pushes in during Mono and out during Forest, so every click lands with the camera at rest.
  step 4   (6 Dec) the page scrolls down to the Frame options (the code stays in view beside them): Frame "Stamp", the caption
           "Scan me" typed key by key (the stamp's own caption follows, in capitals), then Frame "Card" again and back up.
The end state equals the poster state and the camera is already at rest on it, so the loop has no seam. (The caption field keeps its
text, but the Card frame does not draw it and the poster pose does not show the field.)

Pacing (measured, not guessed): a frame takes about 0.15 to 0.5 s to shoot but plays for 1/12 s, so anything the site animated by
itself would run 2 to 5 times too fast. The site animates nothing visible (the code is drawn on a canvas in one go; its "Scans" check
runs once, about 285 ms after an input), so every state is driven by this script, one per frame, and each frame waits for the canvas
to change (when a change is expected), for the site's own scan check to finish and for two animation frames before the screenshot.
Scroll and the virtual camera are script-driven and eased (monotone cubic keys, no overshoot). The only blended frames are the two
50% fades of the real overlay (a dissolve between two shots of the same camera pose, like the pipeline's own).
Layout: the link is never emptied (its text is selected and typed over), because an empty field makes the "People who scan it go
to" note vanish and everything below it jump 20 px.
Private: the picture is made here with Pillow (a sun over waves), never a real photo; the link is Laksh's own site; nothing is
uploaded, downloaded or submitted (the Download buttons are not touched; the site works in the browser).
"""
import base64
import bisect
import math
import os
import tempfile
import time
from io import BytesIO

from PIL import Image, ImageDraw

URL = "https://qrart.lakshpradhwani.com"
TITLE = "QR Art"
DESC = "Blends any picture into a QR code that still scans. Six styles, made in the browser, nothing uploaded."
PREP = None
QUALITY = 52                 # this card only (screens.py default is 60): fine dots compress badly, this keeps it under 1.5 MB
SHOTS = []   # unused: film(page) below shoots this card

FPS = 12
VW, VH = 1280, 720           # the real viewport, in css px (device scale 2)
OUT = (1424, 800)            # frame size the pipeline expects
DISSOLVE = 3                 # last frames dissolve into the first (the camera is already at rest on the same state, so it is invisible)
LINK = "lakshpradhwani.com"  # the site adds https:// itself; Laksh's own site
ART_NAME = "sun-and-waves.png"
STYLES = ["bold", "mono", "ocean", "sunset", "forest", "soft"]
S_STEP3, S_STEP12, S_STEP4 = 690, 350, 1560  # page scroll (css px) that frames step 3 (style chips), steps 1-2 (link, picture), step 4 (frame)
STYLE_FRAMES = 6
CAPTION = "Scan me"


# ---------------------------------------------------------------------------- the picture (made here, never a real photo)
def make_art(n=1200, s=2):
    """A sun with a halo over three waves, flat bold colours that survive being blended into a QR code."""
    w = n * s
    im = Image.new("RGB", (w, w))
    d = ImageDraw.Draw(im)
    top, bot = (252, 240, 222), (255, 214, 170)
    for y in range(w):
        t = y / (w - 1)
        d.line([(0, y), (w, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bot)))
    c = lambda v: int(v * s)
    for r, col in ((400, "#ffe08a"), (310, "#ff6a4d"), (190, "#ff8a5c")):          # halo, sun, sun core
        d.ellipse([c(600 - r), c(500 - r), c(600 + r), c(500 + r)], fill=col)
    d.ellipse([c(130), c(430), c(290), c(590)], fill="#6f4cff")                    # planet
    d.ellipse([c(920), c(300), c(1040), c(420)], fill="#ff9ec7")                   # moon
    for col, y0, amp, ph in (("#1b7f95", 760, 55, 1.1), ("#29b3a8", 880, 50, 2.3), ("#17356f", 1000, 45, .4)):
        pts = [(c(x), c(y0 + amp * math.sin(x / 120 + ph) + 18 * math.sin(x / 47 + ph * 2))) for x in range(0, n + 20, 10)]
        d.polygon(pts + [(c(n), c(n)), (0, c(n))], fill=col)
    for x, y, r in ((250, 880, 14), (470, 820, 10), (700, 905, 12), (900, 850, 14), (1020, 960, 10), (360, 1000, 12)):
        d.ellipse([c(x - r), c(y - r), c(x + r), c(y + r)], fill="#fff4d6")        # sparkles
    buf = BytesIO()
    im.resize((n, n), Image.LANCZOS).save(buf, "PNG")
    return buf.getvalue()


# ---------------------------------------------------------------------------- in-page helpers
JS = r"""(b64) => {
  const qa = window.__qa = {};
  const bin = atob(b64), u8 = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
  const out = document.getElementById('out'), st = document.getElementById('status');
  const tmp = document.createElement('canvas'); tmp.width = tmp.height = 64;
  const tx = tmp.getContext('2d', {willReadFrequently: true}); tx.imageSmoothingQuality = 'high';
  qa.sig = () => {                                   // a fingerprint of what the code canvas shows right now
    tx.clearRect(0, 0, 64, 64); tx.drawImage(out, 0, 0, 64, 64);
    const d = tx.getImageData(0, 0, 64, 64).data; let h = 2166136261 >>> 0;
    for (let i = 0; i < d.length; i++) { h ^= d[i]; h = Math.imul(h, 16777619) >>> 0; }
    return h + (out.classList.contains('stale') ? 's' : '');
  };
  qa.file = () => { const dt = new DataTransfer(); dt.items.add(new File([u8], '%NAME%', {type: 'image/png'})); return dt; };
  qa.dt = null;
  qa.dragEnter = () => { qa.dt = qa.file(); window.dispatchEvent(new DragEvent('dragenter', {dataTransfer: qa.dt, bubbles: true, cancelable: true})); };
  qa.drop = () => { window.dispatchEvent(new DragEvent('drop', {dataTransfer: qa.dt || qa.file(), bubbles: true, cancelable: true})); };
  qa.setRange = (id, v) => { const el = document.getElementById(id); el.value = v; el.dispatchEvent(new Event('input', {bubbles: true})); };
  // wait until the page has redrawn: the status chip left "Checking", the canvas differs from `prev` (if a change is
  // expected, up to maxWait ms), then two animation frames so the compositor has the new pixels
  qa.ready = async (prev, debounced, maxWait) => {
    const sleep = (ms) => new Promise(r => setTimeout(r, ms));
    if (debounced) await sleep(45);                  // the site redraws 14 ms after an input
    const t0 = performance.now();
    for (;;) {
      const fin = st.textContent !== 'Checking', el = performance.now() - t0;
      if (fin && (!prev || qa.sig() !== prev || el > maxWait)) break;
      if (el > 6000) break;
      await sleep(20);
    }
    await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    const s = qa.sig();
    return {sig: s, chip: st.textContent, changed: !prev || s !== prev, consent: !!document.getElementById('consent'),
            overlay: !document.getElementById('dropOverlay').hidden};
  };
}""".replace("%NAME%", ART_NAME)


def ready(page, prev=None, debounced=False, max_wait=1800):
    return page.evaluate("([p, d, m]) => window.__qa.ready(p, d, m)", [prev, debounced, max_wait])


def grab(page):
    return Image.open(BytesIO(page.screenshot(type="jpeg", quality=94, animations="disabled"))).convert("RGB")


def scroll_to(page, y):
    page.evaluate("y => window.scrollTo(0, y)", y)


def drop_picture(page, art):
    """Drag a picture over the page and drop it, the way a person would; falls back to the hidden file input."""
    page.evaluate("window.__qa.dragEnter()")
    page.evaluate("window.__qa.drop()")
    try:
        page.wait_for_function(f"document.getElementById('dropTitle').textContent === '{ART_NAME}'", timeout=4000)
    except Exception:
        path = os.path.join(tempfile.mkdtemp(), ART_NAME)
        open(path, "wb").write(art)
        page.set_input_files("#file", path)
        page.wait_for_function(f"document.getElementById('dropTitle').textContent === '{ART_NAME}'", timeout=5000)


# ---------------------------------------------------------------------------- smooth curves and the virtual camera
class Curve:
    """Monotone cubic through (x, y) keys, at rest at both ends and on every plateau: eased, no overshoot."""

    def __init__(self, keys):
        self.x, self.y = [k[0] for k in keys], [float(k[1]) for k in keys]
        n = len(keys)
        self.h = [self.x[i + 1] - self.x[i] for i in range(n - 1)]
        d = [(self.y[i + 1] - self.y[i]) / self.h[i] for i in range(n - 1)]
        self.m = [0.0] * n
        for i in range(1, n - 1):
            if d[i - 1] * d[i] > 0:
                w1, w2 = 2 * self.h[i] + self.h[i - 1], self.h[i] + 2 * self.h[i - 1]
                self.m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def __call__(self, x):
        if x <= self.x[0]:
            return self.y[0]
        if x >= self.x[-1]:
            return self.y[-1]
        i = bisect.bisect_right(self.x, x) - 1
        t = (x - self.x[i]) / self.h[i]
        t2, t3 = t * t, t * t * t
        return ((2 * t3 - 3 * t2 + 1) * self.y[i] + (t3 - 2 * t2 + t) * self.h[i] * self.m[i]
                + (-2 * t3 + 3 * t2) * self.y[i + 1] + (t3 - t2) * self.h[i] * self.m[i + 1])


def crop(img, z, x1, cy):
    """Virtual camera: a window zoomed by z whose right edge is x1 and whose centre is cy (css px), resized to the frame."""
    w, h = VW / z, VH / z
    x0 = min(max(x1 - w, 0), VW - w)
    y0 = min(max(cy - h / 2, 0), VH - h)
    k = img.width / VW
    return img.resize(OUT, Image.LANCZOS, box=(x0 * k, y0 * k, (x0 + w) * k, (y0 + h) * k))


# ---------------------------------------------------------------------------- the story
def build_plan():
    plan = []

    def add(n, name, **kw):
        plan.extend(dict(name=name, k=k, n=n, **kw) for k in range(n))

    add(4, "poster")         # the finished code
    add(6, "reset")          # remove the picture, scroll up to step 1, select the link
    add(10, "type")          # type the link
    add(2, "plain")          # the plain code for that link
    add(4, "enter")          # a picture is dragged over the page: the site's own drop overlay (soft fade in and out)
    add(1, "drop")           # dropped
    add(10, "sweep")         # Picture strength 0 -> 78: the picture blends in, camera close up on the code
    add(9, "scroll")         # scroll to step 3, camera pulls back
    for i, s in enumerate(STYLES):                  # the last style (Soft) is the poster again: a short rest, then the loop
        add(STYLE_FRAMES if i < len(STYLES) - 1 else 4, "style", preset=s)
    add(7, "down")           # scroll to the Frame options
    add(5, "stamp")          # Frame: Stamp
    add(8, "caption")        # the caption is typed (4 keys groups), then a short hold
    add(5, "card")           # Frame: Card again
    add(7, "up")             # back to step 3: the poster
    add(3, "rest")
    return plan


def film(page):
    art = make_art()
    page.evaluate(JS, base64.b64encode(art).decode())

    # ---- set up the finished state (not filmed): link, picture, style Soft, scrolled to step 3
    scroll_to(page, 0)
    page.wait_for_timeout(300)
    page.fill("#f-url", LINK)
    drop_picture(page, art)
    page.evaluate("document.activeElement && document.activeElement.blur()")
    ready(page, None, True)
    scroll_to(page, S_STEP3)
    page.wait_for_timeout(500)
    r = ready(page)
    if r["consent"]:
        page.get_by_role("button", name="No thanks").first.click(timeout=2000)
        page.wait_for_timeout(400)
    print(f"  setup done: chip {r['chip']!r}, title {page.inner_text('#dropTitle')!r}, link {page.input_value('#f-url')!r}", flush=True)

    plan = build_plan()
    n = len(plan)
    start = {}
    for i, p in enumerate(plan):
        start.setdefault(p["name"], i)
    end = lambda name: max(i for i, p in enumerate(plan) if p["name"] == name)

    # page scroll: poster at step 3, up to steps 1-2 while starting over, back down to step 3 after the picture is in
    scroll = Curve([(0, S_STEP3), (start["reset"], S_STEP3), (end("reset") + 1, S_STEP12), (start["scroll"], S_STEP12),
                    (end("scroll"), S_STEP3), (end("style"), S_STEP3), (end("down"), S_STEP4), (end("card"), S_STEP4),
                    (end("up"), S_STEP3), (n - 1, S_STEP3)])
    # camera: (frame, zoom, right edge of the window in css px, centre y). The wide poses keep the chips and the code in
    # frame with the left edge clear of the text (the drop overlay is shown in a wide pose, so its caption is whole); "macro" (zoom 1.64+, right edge 1280) crops at x >= 500, just right of the
    # editor column, so no half-cut word is in frame and the code fills the frame height. The push in to macro happens just after
    # the drop. The pull back to the poster pose finishes before the last frames, so the loop seam is the same shot.
    s0 = start["style"]                  # every style click lands while the camera is at rest (push in during Mono, pull back during Forest)
    keys = [(0, 1.25, 1118, 338), (start["reset"], 1.25, 1118, 338.5), (start["type"], 1.25, 1118, 339.5),
            (start["drop"], 1.252, 1118, 339.5), (start["sweep"] + 3, 1.64, 1280, 331), (end("sweep"), 1.70, 1280, 331),
            (end("scroll"), 1.25, 1118, 338), (s0 + 6, 1.255, 1118, 338), (s0 + 11, 1.64, 1280, 331),
            (s0 + 24, 1.70, 1280, 331), (s0 + 30, 1.25, 1118, 338), (end("style"), 1.25, 1118, 338),
            (end("down"), 1.25, 1118, 310), (start["up"], 1.25, 1118, 310), (end("up"), 1.25, 1118, 338), (n - 1, 1.25, 1118, 338)]
    zc = Curve([(f, math.log(z)) for f, z, _, _ in keys])
    xc = Curve([(f, x) for f, _, x, _ in keys])
    yc = Curve([(f, y) for f, _, _, y in keys])

    chunks = [LINK[:1]] + [LINK[1 + 2 * i:3 + 2 * i] for i in range(9)]
    chunks = [c for c in chunks if c]
    assert "".join(chunks) == LINK and len(chunks) == 10, chunks

    sig = page.evaluate("window.__qa.sig()")
    frames, log, took = [], [], []
    for f, p in enumerate(plan):
        name, k = p["name"], p["k"]
        t_frame = time.time()
        pose = (math.exp(zc(f)), xc(f), yc(f))
        scroll_to(page, scroll(f))
        prev, deb, other = None, False, None
        if name == "reset" and k == 0:
            page.evaluate("document.getElementById('clearImg').click()")      # Remove picture: the code becomes plain
            prev = sig
        elif name == "reset" and k == 4:
            page.evaluate("(() => { const el = document.getElementById('f-url'); el.focus({preventScroll: true}); el.select(); })()")
        elif name == "type":
            page.keyboard.type(chunks[k])
            prev, deb = sig, True
        elif name == "enter" and k == 0:
            other = crop(grab(page), *pose)                                    # the page just before the overlay, same camera pose
            page.evaluate("window.__qa.setRange('image', 0)")                  # under the overlay: the picture arrives at 0
            page.evaluate("window.__qa.dragEnter()")
            deb = True
        elif name == "enter" and k == 3:                                       # the drop itself: the overlay goes, the picture arrives
            other = crop(grab(page), *pose)                                    # the overlay, same camera pose
            page.evaluate("window.__qa.drop()")
            page.wait_for_function(f"document.getElementById('dropTitle').textContent === '{ART_NAME}'", timeout=5000)
            deb = True
        elif name == "sweep":
            t = (k + 1) / p["n"]
            page.evaluate("v => window.__qa.setRange('image', v)", round(78 * (1 - (1 - t) ** 2)))
            prev, deb = sig, True
        elif name == "style" and k == 0:
            page.locator(f'#presets button[data-preset="{p["preset"]}"]').click(timeout=4000)
            prev = sig
        elif name in ("stamp", "card") and k == 0:
            page.locator(f'button[data-v="{"stamp" if name == "stamp" else "card"}"]').click(timeout=4000)
            prev = sig
        elif name == "caption" and k < 4:
            if k == 0:
                page.evaluate("document.getElementById('caption').focus({preventScroll: true})")
            page.keyboard.type(["S", "ca", "n ", "me"][k])
            prev, deb = sig, True
        r = ready(page, prev, deb, 600 if name == "caption" else 1800)
        sig = r["sig"]
        log.append((f, name, k, r["chip"], r["changed"], r["overlay"], r["consent"]))
        view = crop(grab(page), *pose)
        # the overlay fades in and out as a dissolve between two shots of the same camera pose (no double image)
        shown = Image.blend(other, view, .5) if other is not None else view
        frames.append(shown)
        took.append(time.time() - t_frame)
        if f % 10 == 0:
            print(f"  frame {f:3d}/{n} {name:<7} chip={r['chip']!r}", flush=True)
    bad = [l for l in log if l[3] not in ("Scans", "Checking") or l[6]
           or (not l[4] and (l[1] in ("type", "sweep", "caption") or (l[1] in ("style", "reset", "stamp", "card") and l[2] == 0)))
           or (l[1] == "enter" and l[5] != (l[2] in (0, 1, 2)))]
    print("  frames where something is off:", bad if bad else "none", flush=True)
    print("  scan chip per beat:", sorted({(l[1], l[3]) for l in log}), flush=True)
    print(f"  seconds to shoot one frame: min {min(took):.2f}, median {sorted(took)[len(took) // 2]:.2f}, max {max(took):.2f} "
          f"(each is 1/{FPS} s on screen; the site is never left to animate on its own, so playback is exact)", flush=True)

    # the end state is the poster state: the last frames dissolve into the first (nearly invisible)
    first = frames[0]
    for j in range(DISSOLVE + 1):
        i = len(frames) - DISSOLVE - 1 + j
        frames[i] = Image.blend(frames[i], first, (j + 1) / (DISSOLVE + 2))
    return frames
