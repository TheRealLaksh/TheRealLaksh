"""Cinematic 'live screen' project cards for the profile README (animated WebP, one per project).

    python scripts/screens.py              # every project
    python scripts/screens.py qrart helios # some projects (by key)
    python scripts/screens.py --compose    # re-draw the frame around already-filmed shots (no browser)

Each project lives in scripts/shots/<key>.py: URL, TITLE, DESC, optional PREP(page) run once after load, SHOTS, and
optionally film(page) -> list of PIL frames (1424x800, 12 fps, last frame dissolving into the first) to replace the
default shot-list filming. Only one headless browser films at a time (shotkit.gpu_lock), so runs can queue safely.

Each project is a short trailer of planned shots on the real live site: scroll moves and real clicks, filmed at 2x
resolution so a virtual camera can push in, pull out and pan while staying sharp; dissolves between shots and a
dissolve back to the first frame so the loop has no jump. The frame around it: screen light spilling onto the card
(bias lighting), a glass glare sweep, a slim browser bar with a pulsing LIVE dot, the title and a two-line description.

Needs Playwright Chromium with a real GPU (WebGL sites) and ffmpeg. Output: assets/cine/screen-<key>.webp.
"""
import importlib
import math
import os
import shutil
import subprocess
import sys
import tempfile
from io import BytesIO

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(__file__)
OUT = os.path.join(HERE, "..", "assets", "cine")
FONT = os.path.join(HERE, "fonts")
sys.path.insert(0, HERE)
from shotkit import ease, gpu_lock, lerp  # noqa: E402

FPS = 12
DISSOLVE = 5
GLOW = .22                           # how much screen light spills onto the card
QUALITY = 60                         # WebP quality (size vs detail)
CACHE = os.path.join(tempfile.gettempdir(), "profile-screens-cache")
CW, CH = 760, 590                    # card
SX, SY, SW = 24, 24, 712             # screen box (browser bar + viewport)
BAR = 30
VH = round(SW * 9 / 16)              # 400: viewport height inside the card
SCREEN_BOTTOM = SY + BAR + VH        # 454
VW_PX, VH_PX, DPR = 1280, 720, 2     # real browser viewport


# ---------------------------------------------------------------------------- the projects
# scripts/shots/<key>.py. A shot: frames, optional scroll (y or (y0, y1)) with settle (ms), optional inner panel scroll (y0, y1),
# cam ((zoom0, cx0, cy0), (zoom1, cx1, cy1)) with centres as 0-1 of the viewport, optional keys held during the shot,
# optional clicks {frame: callable(page)}.
KEYS = ["portfolio", "resumedeck", "namma", "qrart", "pdfedit", "helios"]


def load(key):
    return importlib.import_module(f"shots.{key}")


# ---------------------------------------------------------------------------- the frame (static layers, drawn at 2x)
def fonts(scale):
    f = lambda name, size: ImageFont.truetype(os.path.join(FONT, name), int(size * scale))
    return {"title": f("Anton-Regular.ttf", 40), "desc": f("DMMono-Regular.ttf", 17.5), "small": f("DMMono-Regular.ttf", 12.5),
            "live": f("DMMono-Medium.ttf", 13), "idx": f("DMMono-Regular.ttf", 13)}


def wrap(text, font, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if font.getlength(t) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


def static_layers(url, title, desc, index):
    """Card background (under the glow) and overlay (bar, text, rims), both RGBA at final size."""
    k = 2
    F = fonts(k)
    under = Image.new("RGBA", (CW * k, CH * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(under)
    d.rounded_rectangle([0, 0, CW * k - 1, CH * k - 1], 14 * k, fill="#050506")
    over = Image.new("RGBA", (CW * k, CH * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    # browser bar
    d.rounded_rectangle([SX * k, SY * k, (SX + SW) * k, (SY + BAR + 12) * k], 10 * k, fill="#0d1117")
    d.rectangle([SX * k, (SY + BAR) * k, (SX + SW) * k, (SY + BAR + 12) * k], fill=(0, 0, 0, 0))
    d.rectangle([SX * k, (SY + BAR - 1) * k, (SX + SW) * k, (SY + BAR) * k], fill="#21262d")
    for i in range(3):
        x = (SX + 16 + i * 15) * k
        d.ellipse([x, (SY + 11) * k, x + 9 * k, (SY + 20) * k], fill="#30363d")
    host = url.replace("https://", "")
    hw = F["small"].getlength(host)
    px = (SX + SW / 2) * k - hw / 2
    d.rounded_rectangle([px - 14 * k, (SY + 6) * k, px + hw + 14 * k, (SY + 24) * k], 9 * k, fill="#161b22")
    d.text((px, (SY + 15) * k), host, font=F["small"], fill="#8b949e", anchor="lm")
    # rim around the screen and the card
    d.rounded_rectangle([SX * k, SY * k, (SX + SW) * k, SCREEN_BOTTOM * k], 10 * k, outline="#30363d", width=k)
    d.rounded_rectangle([1, 1, CW * k - 2, CH * k - 2], 14 * k, outline="#30363d", width=int(1.5 * k))
    # title block
    ty = SCREEN_BOTTOM + 52
    d.text((26 * k, ty * k), title.upper(), font=F["title"], fill="#f0f6fc", anchor="ls")
    d.text(((CW - 26) * k, ty * k), f"SCENE 02.{index}", font=F["idx"], fill="#6e7681", anchor="rs")
    for i, ln in enumerate(wrap(desc, F["desc"], (CW - 52) * k)[:2]):
        d.text((26 * k, (ty + 30 + i * 25) * k), ln, font=F["desc"], fill="#8b949e", anchor="ls")
    live_x = (SX + SW - 14) * k - F["live"].getlength("LIVE") - 12 * k
    return under.resize((CW, CH), Image.LANCZOS), over.resize((CW, CH), Image.LANCZOS), (live_x / k, SY + 15)


def screen_mask():
    k = 3
    m = Image.new("L", (SW * k, VH * k), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, -20 * k, SW * k - 1, VH * k - 1], 10 * k, fill=255)
    return m.resize((SW, VH), Image.LANCZOS)


def vignette():
    v = Image.new("L", (SW, VH), 0)
    px = v.load()
    for y in range(VH):
        for x in range(SW):
            dx, dy = (x - SW / 2) / (SW / 2), (y - VH / 2) / (VH / 2)
            px[x, y] = int(max(0, min(1, (math.hypot(dx * .85, dy) - .62) / .6)) ** 1.6 * 50)
    return Image.merge("RGBA", (Image.new("L", (SW, VH), 0),) * 3 + (v,))


def glare_band():
    w = 220
    band = Image.new("L", (w, VH * 2), 0)
    px = band.load()
    for x in range(w):
        a = int(26 * math.exp(-((x - w / 2) / (w / 5)) ** 2))
        for y in range(VH * 2):
            px[x, y] = a
    band = band.rotate(-22, expand=True)
    return Image.merge("RGBA", (Image.new("L", band.size, 255),) * 3 + (band,))


def title_fade():
    a = Image.new("L", (CW, CH), 0)
    d = ImageDraw.Draw(a)
    for y in range(SCREEN_BOTTOM, CH):
        d.line([(0, y), (CW, y)], fill=int(235 * min(1, (y - SCREEN_BOTTOM) / 46)))
    return Image.merge("RGBA", (Image.new("L", (CW, CH), 5), Image.new("L", (CW, CH), 5), Image.new("L", (CW, CH), 6), a))


FADE = None


# ---------------------------------------------------------------------------- compose one frame
def compose(view, k, n, layers):
    under, over, (lx, ly), mask, vig, glare = layers
    card = under.copy()
    # bias light: the screen's colours, blurred, spilling around it
    small = view.resize((48, 27), Image.BILINEAR)
    glow = Image.new("RGB", (CW // 4, CH // 4), "#050506")
    glow.paste(small.resize((SW // 4 + 16, VH // 4 + 16)), (SX // 4 - 8, (SY + BAR) // 4 - 8))
    glow = glow.filter(ImageFilter.GaussianBlur(14)).resize((CW, CH), Image.BILINEAR)
    base = Image.blend(Image.new("RGB", (CW, CH), "#050506"), glow, GLOW).convert("RGBA")
    base.alpha_composite(FADE)
    card = Image.composite(base, card, under.split()[3])
    screen = view.resize((SW, VH), Image.LANCZOS).convert("RGBA")
    screen.alpha_composite(vig)
    t = (k % n) / n                                   # one glare sweep per loop, in the middle
    if .42 < t < .62:
        gx = int(lerp(-glare.width, SW + 40, (t - .42) / .2))
        layer = Image.new("RGBA", (SW, VH), (0, 0, 0, 0))
        layer.paste(glare, (gx, -VH // 2), glare)
        screen.alpha_composite(layer)
    card.paste(screen, (SX, SY + BAR), mask)
    card.alpha_composite(over)
    return card.convert("RGB")


# ---------------------------------------------------------------------------- filming
def camera(img, z, cx, cy):
    W, H = img.size
    w, h = W / z, H / z
    x0 = min(max(cx * W - w / 2, 0), W - w)
    y0 = min(max(cy * H - h / 2, 0), H - h)
    return img.crop((round(x0), round(y0), round(x0 + w), round(y0 + h)))


def film(page, shots):
    grab = lambda: Image.open(BytesIO(page.screenshot(type="jpeg", quality=94))).convert("RGB")
    clips = []
    for s in shots:
        frames = []
        if "scroll" in s and not isinstance(s["scroll"], tuple):
            page.evaluate(f"window.scrollTo(0, {s['scroll']})")
            page.wait_for_timeout(s.get("settle", 900))
        if isinstance(s.get("scroll"), tuple):
            page.evaluate(f"window.scrollTo(0, {s['scroll'][0]})")
            page.wait_for_timeout(s.get("settle", 900))
        if "inner" in s:
            page.evaluate(f"window.__sc && (window.__sc.scrollTop = {s['inner'][0]})")
        if s.get("keys"):
            page.keyboard.down(s["keys"])
        n = s["frames"]
        for i in range(n):
            e = ease(i / max(n - 1, 1))
            if isinstance(s.get("scroll"), tuple):
                page.evaluate(f"window.scrollTo(0, {lerp(*s['scroll'], e):.0f})")
            if "inner" in s:
                page.evaluate(f"window.__sc && (window.__sc.scrollTop = {lerp(*s['inner'], e):.0f})")
            if i in s.get("clicks", {}):
                s["clicks"][i](page)
            page.wait_for_timeout(55)
            (z0, x0, y0), (z1, x1, y1) = s["cam"]
            frames.append(camera(grab(), lerp(z0, z1, e), lerp(x0, x1, e), lerp(y0, y1, e)).resize((SW * 2, VH * 2), Image.LANCZOS))
        if s.get("keys"):
            page.keyboard.up(s["keys"])
        clips.append(frames)
    # dissolves between shots, and from the last shot back into the first frame
    out = list(clips[0])
    for c in clips[1:]:
        tail = out[-1]
        for j in range(min(DISSOLVE, len(c))):
            c[j] = Image.blend(tail, c[j], (j + 1) / (DISSOLVE + 1))
        out += c
    first = out[0]
    for j in range(DISSOLVE + 1):
        i = len(out) - DISSOLVE - 1 + j
        out[i] = Image.blend(out[i], first, (j + 1) / (DISSOLVE + 2))
    return out


def end_card(key, title, n=20):
    """Last beat of each trailer: real Lighthouse scores (desktop), measured on the date shown. Frames at 2x screen size."""
    import json
    path = os.path.join(HERE, "lighthouse.json")
    lh = json.load(open(path, encoding="utf-8")).get(key) if os.path.exists(path) else None
    if not lh:
        return []
    W2, H2 = SW * 2, VH * 2
    F = {"t": ImageFont.truetype(os.path.join(FONT, "Anton-Regular.ttf"), 62), "n": ImageFont.truetype(os.path.join(FONT, "Anton-Regular.ttf"), 64),
         "l": ImageFont.truetype(os.path.join(FONT, "DMMono-Regular.ttf"), 22), "s": ImageFont.truetype(os.path.join(FONT, "DMMono-Regular.ttf"), 21)}
    rings = [("PERFORMANCE", lh["performance"]), ("ACCESSIBILITY", lh["accessibility"]), ("BEST PRACTICES", lh["best"]), ("SEO", lh["seo"])]
    when = __import__("datetime").date.fromisoformat(lh["date"]).strftime("%d %b %Y").upper()
    frames = []
    for i in range(n):
        p = ease(min(1, i / (n * .6)))
        im = Image.new("RGB", (W2, H2), "#050506")
        d = ImageDraw.Draw(im)
        d.text((W2 / 2, 120), f"{title.upper()}  /  LIGHTHOUSE", font=F["t"], fill="#f0f6fc", anchor="ms")
        for j, (lab, v) in enumerate(rings):
            cx, cy, r = W2 / 2 + (j - 1.5) * 300, 360, 92
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline="#30363d", width=10)
            col = "#f0f6fc" if v >= 90 else "#c9d1d9" if v >= 50 else "#8b949e"
            d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * v / 100 * p, fill=col, width=10)
            d.text((cx, cy + 22), str(round(v * p)), font=F["n"], fill="#f0f6fc", anchor="ms")
            d.text((cx, cy + r + 52), lab, font=F["l"], fill="#8b949e", anchor="ms")
        d.text((W2 / 2, H2 - 110), f"LCP {lh['lcp'].replace(chr(160), ' ')}   /   CLS {lh['cls']}", font=F["s"], fill="#c9d1d9", anchor="ms")
        d.text((W2 / 2, H2 - 70), f"MEASURED {when}  /  DESKTOP  /  REAL RUN, NOT A MOCK-UP", font=F["s"], fill="#6e7681", anchor="ms")
        frames.append(im)
    return frames


def render(index, key, url, title, desc, views, quality=None):   # quality: a card's own WebP quality (module QUALITY), default QUALITY
    global FADE
    FADE = FADE or title_fade()
    views = list(views)
    tail = end_card(key, title)
    if tail:  # dissolve into the end card, hold it, and let the loop dissolve from it back to frame 1
        cut = len(views) - DISSOLVE - 1   # drop the old loop dissolve frames; rebuild it after the end card
        views = views[:cut]
        for j in range(DISSOLVE):
            tail[j] = Image.blend(views[-1], tail[j], (j + 1) / (DISSOLVE + 1))
        views += tail + [tail[-1]] * 6
        first = views[0]
        for j in range(DISSOLVE + 1):
            i = len(views) - DISSOLVE - 1 + j
            views[i] = Image.blend(views[i], first, (j + 1) / (DISSOLVE + 2))
    tmp = tempfile.mkdtemp()
    try:
        under, over, live = static_layers(url, title, desc, index)
        layers = (under, over, live, screen_mask(), vignette(), glare_band())
        for k, v in enumerate(views):
            compose(v, k, len(views), layers).save(os.path.join(tmp, f"{k:03d}.png"))
        out = os.path.join(OUT, f"screen-{key}.webp")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%03d.png"),
                        "-c:v", "libwebp_anim", "-lossless", "0", "-q:v", str(quality or QUALITY), "-compression_level", "6", "-loop", "0", out], check=True)
        print(f"  {key:<11} {len(views)} frames  {len(views) / FPS:4.1f}s  {os.path.getsize(out) / 1024:6.0f} KB")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def cache_dir(key):
    return os.path.join(CACHE, key)


def shoot(mod):
    """Film one project in a real-GPU Chromium, one browser at a time across every run (gpu_lock)."""
    with gpu_lock(), sync_playwright() as p:
        b = p.chromium.launch(channel="chromium", args=["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"])  # real GPU: WebGL sites need it
        try:
            page = b.new_page(viewport={"width": VW_PX, "height": VH_PX}, device_scale_factor=DPR)
            try:
                page.goto(mod.URL, wait_until="domcontentloaded", timeout=60000)
                try:
                    page.wait_for_load_state("networkidle", timeout=15000)
                except Exception:
                    pass
                page.wait_for_timeout(3000)
                for label in ("No thanks", "Decline", "Reject all", "Reject", "Only necessary"):  # always the privacy-preserving choice
                    try:
                        page.get_by_role("button", name=label).first.click(timeout=600)
                        page.wait_for_timeout(400)
                        break
                    except Exception:
                        pass
                page.add_style_tag(content="html,*{scroll-behavior:auto!important}::-webkit-scrollbar{display:none}")
                if getattr(mod, "PREP", None):
                    mod.PREP(page)
                return mod.film(page) if hasattr(mod, "film") else film(page, mod.SHOTS)
            finally:
                page.close()
        finally:
            b.close()


def record(index, key):
    mod = load(key)
    views = shoot(mod)
    d = cache_dir(key)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for k, v in enumerate(views):
        v.save(os.path.join(d, f"{k:03d}.jpg"), quality=95)
    render(index, key, mod.URL, mod.TITLE, mod.DESC, views, getattr(mod, "QUALITY", None))  # the lock is already released: composing runs beside other filming


def main():
    want = [a for a in sys.argv[1:] if not a.startswith("--")]
    os.makedirs(OUT, exist_ok=True)
    if "--compose" in sys.argv:  # re-draw the frame around already-filmed shots
        for i, key in enumerate(KEYS, 1):
            if (not want or key in want) and os.path.isdir(cache_dir(key)):
                mod = load(key)
                files = sorted(os.listdir(cache_dir(key)))
                render(i, key, mod.URL, mod.TITLE, mod.DESC, [Image.open(os.path.join(cache_dir(key), f)).convert("RGB") for f in files], getattr(mod, "QUALITY", None))
        return
    for i, key in enumerate(KEYS, 1):
        if want and key not in want:
            continue
        try:
            record(i, key)
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"  {key:<11} FAILED {str(e)[:300]}")


if __name__ == "__main__":
    main()
