"""Record each live project site as a looping 'mini TV' project card (animated WebP) for the profile README.

    python scripts/screens.py            # all projects
    python scripts/screens.py resumedeck # one project (by key)

Needs Playwright (Chromium) and ffmpeg. Output: assets/cine/screen-<key>.webp (720x500).
"""
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(__file__)
OUT = os.path.join(HERE, "..", "assets", "cine")
FONT = os.path.join(HERE, "fonts")

PROJECTS = [
    ("portfolio", "https://lakshpradhwani.com", "Portfolio", "Scroll-driven motion, Three.js scenes, a /hire page and an AI chat."),
    ("resumedeck", "https://resumedeck.lakshpradhwani.com", "ResumeDeck", "Free ATS resume builder: live preview, ATS check, text PDF, share links."),
    ("namma", "https://namma-space-claudus.pages.dev", "Namma Space", "Techfest IIT Bombay 2026: a phone video turned into a walkable 3D twin."),
    ("qrart", "https://qrart.lakshpradhwani.com", "QR Art", "Blends any picture into a QR code that still scans. Runs in the browser."),
    ("vaultara", "https://vaultara-five.vercel.app", "Vaultara", "Privacy-first gov-tech: store, manage and share citizen documents."),
    ("helios", "https://musicplayerlaksh.netlify.app", "Helios", "Lightweight music player with smooth controls and an animated UI."),
    ("calibridge", "https://calibridge.netlify.app", "CaliBridge", "Event calendar with month switching, local sync and animated UI."),
]

CW, CH = 720, 500
VX, VY, VW = 20, 48, 680
VH = round(VW * 9 / 16)
FPS = 12


def ease(t):
    return 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2


def card_frame(shot, url, title, desc, k, fonts):
    mono, monob, small = fonts
    im = Image.new("RGB", (CW, CH), "#000000")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, CW - 1, CH - 1], 12, fill="#050506", outline="#30363d", width=2)
    d.rounded_rectangle([VX, 20, VX + VW, VY + VH], 8, fill="#0d1117", outline="#30363d", width=1)
    for i, c in enumerate(("#3a3f46", "#3a3f46", "#3a3f46")):
        d.ellipse([VX + 14 + i * 16, 29, VX + 24 + i * 16, 39], fill=c)
    host = url.replace("https://", "")
    d.rounded_rectangle([VX + 70, 26, VX + 70 + 16 + small.getlength(host), 42], 8, fill="#161b22")
    d.text((VX + 78, 28), host, font=small, fill="#8b949e")
    pulse = .35 + .65 * abs(((k % FPS) / FPS) * 2 - 1)
    red = tuple(int(a * pulse + b * (1 - pulse)) for a, b in zip((255, 75, 75), (60, 20, 20)))
    lw = monob.getlength("LIVE")
    d.ellipse([VX + VW - 26 - lw, 30, VX + VW - 18 - lw, 38], fill=red)
    d.text((VX + VW - 12 - lw, 26), "LIVE", font=monob, fill="#f0f6fc")
    im.paste(shot.resize((VW, VH), Image.LANCZOS), (VX, VY))
    d.text((24, VY + VH + 16), title, font=monob.font_variant(size=24), fill="#f0f6fc")
    d.text((24, VY + VH + 50), desc, font=mono, fill="#8b949e")
    return im


def walk_3d(page, grab):
    """Namma Space: wait for the scan, enter, then pan, walk and turn like a camera operator."""
    btn = page.get_by_role("button", name="Enter")
    for _ in range(90):
        if btn.is_enabled():
            break
        page.wait_for_timeout(1000)
    btn.click()
    page.wait_for_timeout(1500)
    try:
        page.get_by_role("button", name="Start exploring").click(timeout=3000)
    except Exception:
        pass
    page.wait_for_timeout(1500)
    shots = []
    for key, frames in (("ArrowLeft", 26), ("w", 26), ("ArrowRight", 25)):
        page.keyboard.down(key)
        for _ in range(frames):
            page.wait_for_timeout(70)
            shots.append(grab())
        page.keyboard.up(key)
    return shots


def record(page, key, url, title, desc, tmp, fonts):
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    if key == "namma":
        from io import BytesIO
        shots = walk_3d(page, lambda: Image.open(BytesIO(page.screenshot())).convert("RGB"))
        return encode(key, url, title, desc, tmp, fonts, shots, "3d walk")
    try:
        page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
        pass
    page.wait_for_timeout(3500)
    for label in ("No thanks", "Decline", "Reject all", "Reject", "Only necessary"):  # always the privacy-preserving choice
        try:
            page.get_by_role("button", name=label).first.click(timeout=700)
            page.wait_for_timeout(400)
            break
        except Exception:
            pass
    page.add_style_tag(content="html,*{scroll-behavior:auto!important}::-webkit-scrollbar{display:none}")
    span = page.evaluate("Math.max(document.documentElement.scrollHeight, document.body.scrollHeight) - innerHeight")
    target = "window.scrollTo(0, Y)"
    if span <= 200:  # single-screen app: scroll its biggest inner panel instead
        inner = page.evaluate("""() => { const els = [...document.querySelectorAll('*')].filter(e => { const s = getComputedStyle(e);
            return /(auto|scroll)/.test(s.overflowY) && e.scrollHeight - e.clientHeight > 200 && e.clientHeight > 200; });
            els.sort((a, b) => b.clientWidth * b.clientHeight - a.clientWidth * a.clientHeight);
            if (!els.length) return 0; window.__sc = els[0]; return els[0].scrollHeight - els[0].clientHeight; }""")
        if inner > 200:
            span, target = inner, "window.__sc.scrollTop = Y"
    span = min(span, 2600)
    shots = []

    def grab():
        from io import BytesIO
        return Image.open(BytesIO(page.screenshot())).convert("RGB")

    if span > 200:  # scroll down, hold, come back
        for i in range(6):
            shots.append(grab())
        n = 40
        down = []
        for i in range(1, n + 1):
            page.evaluate(target.replace("Y", f"{span * ease(i / n):.0f}"))
            page.wait_for_timeout(120)
            down.append(grab())
        shots += down + [down[-1]] * 8 + down[::-2][1:] + [shots[0]] * 4
    else:  # a single-screen app: film it over time
        for i in range(60):
            page.wait_for_timeout(110)
            shots.append(grab())
    return encode(key, url, title, desc, tmp, fonts, shots, f"scroll {span}px")


def encode(key, url, title, desc, tmp, fonts, shots, note):
    for k, s in enumerate(shots):
        card_frame(s, url, title, desc, k, fonts).save(os.path.join(tmp, f"{k:03d}.png"))
    out = os.path.join(OUT, f"screen-{key}.webp")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%03d.png"),
                    "-c:v", "libwebp_anim", "-lossless", "0", "-q:v", "70", "-compression_level", "6", "-loop", "0", out], check=True)
    print(f"  {key:<11} {len(shots)} frames  {os.path.getsize(out) / 1024:7.0f} KB  {note}")


def main():
    want = sys.argv[1:]
    fonts = (ImageFont.truetype(os.path.join(FONT, "DMMono-Regular.ttf"), 15), ImageFont.truetype(os.path.join(FONT, "DMMono-Medium.ttf"), 13),
             ImageFont.truetype(os.path.join(FONT, "DMMono-Regular.ttf"), 12))
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chromium", args=["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"])  # real GPU: WebGL sites need it
        for key, url, title, desc in PROJECTS:
            if want and key not in want:
                continue
            tmp = tempfile.mkdtemp()
            page = b.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
            try:
                record(page, key, url, title, desc, tmp, fonts)
            except Exception as e:
                print(f"  {key:<11} FAILED {e}")
            finally:
                page.close()
                shutil.rmtree(tmp, ignore_errors=True)
        b.close()


if __name__ == "__main__":
    main()
